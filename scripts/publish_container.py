"""Publish a previously qualified image; authentication is supplied only by CI."""
import argparse
import json
import re
import subprocess

REGISTRY_IMAGE = 'ghcr.io/hyperme-sh/product-template/runtime'
NOT_FOUND_RE = re.compile(
    r'manifest unknown|name unknown|not found|no such manifest|repository does not exist',
    re.IGNORECASE,
)
_PUBLICATION_DIGEST_RE = re.compile(
    r'(?P<tag>test|sha-[0-9a-f]{40}|latest|v?0\.1\.\d+(?:-(?:alpha|beta|rc)\.\d+)?):\s*digest:\s*'
    r'(?P<digest>sha256:[0-9a-f]{64})',
    re.IGNORECASE,
)


def publication_plan(revision, image_id, channel, version=None, *, publish_latest=False):
    if not re.fullmatch(r'[0-9a-f]{40}', revision):
        raise ValueError('Expected full qualified source revision')
    if not re.fullmatch(r'sha256:[0-9a-f]{64}', image_id):
        raise ValueError('Expected qualified local image ID')
    if channel == 'main' and version is None:
        tags = [f'sha-{revision}']
        if publish_latest:
            tags.append('latest')
        immutable = REGISTRY_IMAGE + f':sha-{revision}'
    elif channel == 'release' and version and re.fullmatch(
            r'v?0\.1\.[0-9]+(?:-(?:alpha|beta|rc)\.[0-9]+)?', version):
        tags = [version.removeprefix('v')]
        immutable = None
    else:
        raise ValueError('Use main channel or an explicitly authorized 0.1 release version')
    return {'image_id': image_id, 'revision': revision,
            'targets': [REGISTRY_IMAGE + ':' + tag for tag in tags],
            'immutable_target': immutable}


def parse_publication_digest_record(line):
    """Parse qualification or promotion logs, including legacy ``test: digest:`` lines."""
    match = _PUBLICATION_DIGEST_RE.search(line)
    if not match:
        raise ValueError('Unrecognized publication digest record')
    return match.group('tag').lower(), match.group('digest')


def _inspect_local(run, image_ref):
    result = run(['docker', 'image', 'inspect', image_ref],
                 check=True, capture_output=True, text=True)
    inspected, = json.loads(result.stdout)
    return inspected


def _remote_config_digest(run, image_ref):
    result = run(
        ['docker', 'buildx', 'imagetools', 'inspect', image_ref, '--raw'],
        capture_output=True, text=True,
    )
    if result.returncode != 0:
        combined = (result.stdout or '') + (result.stderr or '')
        if NOT_FOUND_RE.search(combined):
            raise LookupError(image_ref)
        raise RuntimeError(f'Registry inspect failed for {image_ref}: {combined}')
    try:
        manifest = json.loads(result.stdout or '')
    except json.JSONDecodeError as exc:
        raise RuntimeError(f'Invalid registry manifest JSON for {image_ref}: {exc}') from exc
    config = manifest.get('config')
    if not isinstance(config, dict):
        raise RuntimeError(f'Registry manifest for {image_ref} missing config object')
    digest = config.get('digest')
    if not isinstance(digest, str) or not re.fullmatch(r'sha256:[0-9a-f]{64}', digest):
        raise RuntimeError(f'Unexpected config digest for {image_ref}: {digest!r}')
    return digest


def registry_tag_absent(run, image_ref):
    try:
        _remote_config_digest(run, image_ref)
    except LookupError:
        return True
    return False


def preflight_immutable_tag(plan, run=subprocess.run):
    immutable = plan.get('immutable_target')
    if not immutable:
        return {'status': 'not_applicable'}
    if registry_tag_absent(run, immutable):
        return {'status': 'absent', 'immutable': immutable}
    remote_id = _remote_config_digest(run, immutable)
    if remote_id != plan['image_id']:
        raise ValueError(
            f'Existing {immutable} config digest {remote_id} differs from qualified {plan["image_id"]}')
    return {'status': 'present', 'immutable': immutable, 'image_id': remote_id}


def publish(plan, run=subprocess.run, *, preflight=None):
    local = _inspect_local(run, plan['image_id'])
    revision_label = local['Config'].get('Labels', {}).get('org.opencontainers.image.revision')
    if local['Id'] != plan['image_id'] or revision_label != plan['revision']:
        raise ValueError('Qualified image identity or revision changed')

    if preflight is None:
        preflight = preflight_immutable_tag(plan, run=run)
    if preflight['status'] == 'present':
        immutable = plan['immutable_target']
        targets = [t for t in plan['targets'] if t != immutable]
    elif preflight['status'] == 'absent':
        targets = list(plan['targets'])
    else:
        targets = list(plan['targets'])

    for target in targets:
        try:
            run(['docker', 'tag', plan['image_id'], target], check=True)
            run(['docker', 'push', target], check=True)
            run(['docker', 'pull', target], check=True)
            remote = _inspect_local(run, target)
            if remote['Id'] != plan['image_id']:
                raise ValueError('Published tag differs from qualified image')
            print(json.dumps({'published': target, 'image_id': remote['Id'],
                              'registry_digests': remote.get('RepoDigests', []),
                              'revision': plan['revision']}))
        finally:
            run(['docker', 'image', 'rm', target], check=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--revision', required=True)
    parser.add_argument('--image-id', required=True)
    parser.add_argument('--channel', choices=['main', 'release'], required=True)
    parser.add_argument('--version')
    parser.add_argument('--publish-latest', action='store_true',
                        help='Also move :latest (main channel only; caller must verify main tip)')
    parser.add_argument('--publish', action='store_true')
    args = parser.parse_args()
    plan = publication_plan(
        args.revision, args.image_id, args.channel, args.version,
        publish_latest=args.publish_latest,
    )
    print(json.dumps(plan, indent=2))
    if args.publish:
        publish(plan)