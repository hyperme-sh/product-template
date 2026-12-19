import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

spec = importlib.util.spec_from_file_location('publication', Path(__file__).resolve().parents[1] / 'scripts/publish_container.py')
publication = importlib.util.module_from_spec(spec)
spec.loader.exec_module(publication)
REVISION = 'a' * 40
IMAGE = 'sha256:' + 'b' * 64
IMMUTABLE = publication.REGISTRY_IMAGE + f':sha-{REVISION}'


def oci_image_manifest(config_digest):
    return json.dumps({
        'schemaVersion': 2,
        'mediaType': 'application/vnd.oci.image.manifest.v1+json',
        'config': {
            'mediaType': 'application/vnd.oci.image.config.v1+json',
            'digest': config_digest,
            'size': 4096,
        },
        'layers': [{
            'mediaType': 'application/vnd.oci.image.layer.v1.tar+gzip',
            'digest': 'sha256:' + 'd' * 64,
            'size': 1,
        }],
    })


def imagetools_raw_response(config_digest, *, absent=False, error=()):
    if absent:
        return SimpleNamespace(returncode=1, stdout='', stderr='manifest unknown')
    if error:
        code, stderr = error
        return SimpleNamespace(returncode=code, stdout='', stderr=stderr)
    return SimpleNamespace(returncode=0, stdout=oci_image_manifest(config_digest), stderr='')


def test_main_channel_includes_immutable_sha_tag():
    plan = publication.publication_plan(REVISION, IMAGE, 'main')
    assert plan['targets'] == [IMMUTABLE]
    assert plan['immutable_target'] == IMMUTABLE


def test_main_channel_moves_latest_only_when_requested():
    plan = publication.publication_plan(REVISION, IMAGE, 'main', publish_latest=True)
    assert plan['targets'] == [IMMUTABLE, publication.REGISTRY_IMAGE + ':latest']


@pytest.mark.parametrize('version', ['0.1.0', 'v0.1.1', '0.1.2-rc.1'])
def test_release_versions_are_immutable_only(version):
    plan = publication.publication_plan(REVISION, IMAGE, 'release', version)
    assert plan['targets'] == [publication.REGISTRY_IMAGE + ':' + version.removeprefix('v')]
    assert plan['immutable_target'] is None


@pytest.mark.parametrize('channel,version', [('test', None), ('main', '0.1.0'), ('release', None),
    ('release', '0.24.0'), ('release', '../escape'), ('release', '$(command)'), ('release', 'main')])
def test_unsafe_or_unauthorized_tag_forms_fail(channel, version):
    with pytest.raises(ValueError):
        publication.publication_plan(REVISION, IMAGE, channel, version)


def test_legacy_publication_log_digest_records():
    tag, digest = publication.parse_publication_digest_record(
        'qualification complete; test: digest: sha256:' + 'c' * 64)
    assert tag == 'test'
    assert digest == 'sha256:' + 'c' * 64
    tag, digest = publication.parse_publication_digest_record(
        f'main publish sha-{REVISION}: digest: {IMAGE}')
    assert tag == f'sha-{REVISION}'
    assert digest == IMAGE


@pytest.mark.parametrize('change', [None, 'id', 'revision', 'push', 'remote'])
def test_publish_checks_identity_and_cleans_local_tag(change):
    calls = []

    def run(args, **kwargs):
        calls.append(args)
        if args[1:3] == ['image', 'inspect']:
            return SimpleNamespace(stdout=json.dumps([{'Id': IMAGE if change != 'id' and not (change == 'remote' and args[-1] != IMAGE) else 'wrong',
                'Config': {'Labels': {'org.opencontainers.image.revision': REVISION if change != 'revision' else 'wrong'}}}]))
        if len(args) >= 3 and args[1] == 'buildx':
            return imagetools_raw_response(IMAGE, absent=True)
        if args[1] == 'push' and change == 'push':
            raise RuntimeError('push refused')
        return SimpleNamespace(returncode=0, stdout='', stderr='')

    plan = publication.publication_plan(REVISION, IMAGE, 'main')
    if change:
        with pytest.raises((ValueError, RuntimeError)):
            publication.publish(plan, run)
    else:
        publication.publish(plan, run)
    if change in ('id', 'revision'):
        assert len(calls) == 1
    else:
        assert ['docker', 'tag', IMAGE, plan['targets'][0]] in calls
        assert calls[-1] == ['docker', 'image', 'rm', plan['targets'][0]]


def test_preflight_refuses_digest_mismatch_before_any_push():
    calls = []

    def run(args, **kwargs):
        calls.append(args)
        if args[1:3] == ['image', 'inspect']:
            return SimpleNamespace(stdout=json.dumps([{'Id': IMAGE,
                'Config': {'Labels': {'org.opencontainers.image.revision': REVISION}}}]))
        if len(args) >= 3 and args[1] == 'buildx':
            return imagetools_raw_response(IMAGE[:-1] + 'c')
        raise AssertionError(args)

    plan = publication.publication_plan(REVISION, IMAGE, 'main', publish_latest=True)
    with pytest.raises(ValueError, match='differs'):
        publication.publish(plan, run)
    assert not any(c[1] == 'push' for c in calls)


def test_preflight_skips_immutable_push_when_sha_tag_already_matches():
    calls = []

    def run(args, **kwargs):
        calls.append((args, kwargs))
        if args[1:3] == ['image', 'inspect']:
            payload = {'Id': IMAGE, 'Config': {'Labels': {'org.opencontainers.image.revision': REVISION}}}
            if args[-1] != IMAGE:
                payload['RepoDigests'] = []
            return SimpleNamespace(stdout=json.dumps([payload]))
        if len(args) >= 3 and args[1] == 'buildx':
            return imagetools_raw_response(IMAGE)
        if args[1] in ('tag', 'push', 'pull', 'image'):
            return SimpleNamespace(returncode=0, stdout='', stderr='')
        raise AssertionError(args)

    plan = publication.publication_plan(REVISION, IMAGE, 'main', publish_latest=True)
    publication.publish(plan, lambda *a, **k: run(a[0], **k))
    pushed = [c[0] for c in calls if c[0][1] == 'push']
    assert pushed == [['docker', 'push', publication.REGISTRY_IMAGE + ':latest']]
    assert IMMUTABLE not in [t for p in pushed for t in p]


def test_remote_config_digest_parses_raw_oci_manifest():
    captured = []

    def run(args, **kwargs):
        captured.append(args)
        assert '--raw' in args
        return imagetools_raw_response(IMAGE)

    assert publication._remote_config_digest(run, IMMUTABLE) == IMAGE
    assert captured[0][-1] == '--raw'


@pytest.mark.parametrize('stdout,message', [
    ('not-json', 'Invalid registry manifest JSON'),
    ('{}', 'missing config object'),
    (json.dumps({'config': {}}), 'Unexpected config digest'),
])
def test_remote_config_digest_rejects_malformed_manifest(stdout, message):
    def run(args, **kwargs):
        return SimpleNamespace(returncode=0, stdout=stdout, stderr='')

    with pytest.raises(RuntimeError, match=message):
        publication._remote_config_digest(run, IMMUTABLE)


def test_registry_transient_errors_fail_closed():
    def run(args, **kwargs):
        if len(args) >= 3 and args[1] == 'buildx':
            return imagetools_raw_response(IMAGE, error=(503, 'service unavailable'))
        if args[1:3] == ['image', 'inspect']:
            return SimpleNamespace(returncode=0, stdout=json.dumps([{'Id': IMAGE,
                'Config': {'Labels': {'org.opencontainers.image.revision': REVISION}}}]))

    plan = publication.publication_plan(REVISION, IMAGE, 'main')
    with pytest.raises(RuntimeError, match='Registry inspect failed'):
        publication.publish(plan, run)


def test_active_publication_is_main_only_with_sha_and_optional_latest():
    root = Path(__file__).resolve().parents[1]
    workflow = (root / '.github/workflows/ghcr-main.yml').read_text()
    triggers = workflow.split('\non:\n', 1)[1].split('\npermissions:', 1)[0]
    assert triggers == '  push:\n    branches: [main]'
    assert "github.ref == 'refs/heads/main'" in workflow
    assert '--channel main --publish' in workflow
    assert '--publish-latest' in workflow
    assert '--channel release' not in workflow
    assert 'runtime:test' not in workflow
    assert 'runs-on: ubuntu-24.04' in workflow
    assert 'cancel-in-progress: false' in workflow
    assert workflow.index('bash scripts/check-container.sh') < workflow.index('docker login')
    assert 'upload-artifact' not in workflow