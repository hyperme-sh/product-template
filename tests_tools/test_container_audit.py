import importlib.util
import io
import json
from pathlib import Path
import tarfile
import zipfile

import pytest

spec = importlib.util.spec_from_file_location('container_audit', Path(__file__).resolve().parents[1] / 'scripts/container_audit.py')
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


def archive(files):
    output = io.BytesIO()
    with tarfile.open(fileobj=output, mode='w') as tar:
        for name, data in files.items():
            info = tarfile.TarInfo(name)
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
    return output.getvalue()


def image(tmp_path, layers, user='65532:65532'):
    data = {f'{i}/layer.tar': archive(files) for i, files in enumerate(layers)}
    data['config.json'] = json.dumps({'config': {'User': user}}).encode()
    data['manifest.json'] = json.dumps([{'Config': 'config.json', 'Layers': list(data)[:-1]}]).encode()
    path = tmp_path / 'image.tar'
    path.write_bytes(archive(data))
    return path


def test_hidden_hosted_code_in_lower_layer_is_rejected(tmp_path):
    path = image(tmp_path, [{'opt/site-packages/hosted_example/__init__.py': b''},
                            {'opt/site-packages/.wh.hosted_example': b''}])
    with pytest.raises(ValueError, match='Hosted'):
        audit.layers(path, tmp_path / 'out')


def test_layers_keep_all_regular_bytes_for_secret_scan(tmp_path):
    path = image(tmp_path, [{'opt/value': b'old'}, {'opt/value': b'new'}])
    out = tmp_path / 'out'
    assert audit.layers(path, out)['layers'] == 2
    assert (out / '0/opt/value').read_bytes() == b'old'
    assert (out / '1/opt/value').read_bytes() == b'new'


@pytest.mark.parametrize('name', ['/absolute', '../escape'])
def test_unsafe_layer_path_is_rejected(tmp_path, name):
    with pytest.raises(ValueError, match='Unsafe'):
        audit.layers(image(tmp_path, [{name: b''}]), tmp_path / 'out')


def test_root_image_is_rejected(tmp_path):
    with pytest.raises(ValueError, match='unprivileged'):
        audit.layers(image(tmp_path, [], user='root'), tmp_path / 'out')


def test_neutral_event_contracts_are_allowed_but_provider_code_is_not():
    audit.check_member('controlplane_events/schemas/payment.succeeded.v4.json', b'{}')
    audit.check_member('google/api/billing.proto', b'message Billing {}')
    with pytest.raises(ValueError, match='Hosted'):
        audit.check_member('api/usecases/billing_record_service.py', b'')
    with pytest.raises(ValueError, match='Unreviewed import'):
        audit.check_member('api/messaging.py', b'import hosted_example')
    with pytest.raises(ValueError, match='Unreviewed distribution'):
        audit.check_member('example.dist-info/METADATA', b'Name: example-provider\n')


@pytest.mark.parametrize('namespace', ['stripe', 'controlplane_billing', 'payment_service'])
def test_locked_wheel_with_provider_package_is_rejected(tmp_path, namespace):
    # The distribution itself is in the lock. Inspect all its members before install.
    with zipfile.ZipFile(tmp_path / 'controlplane_core-0.1.2-py3-none-any.whl', 'w') as wheel:
        wheel.writestr('controlplane_core-0.1.2.dist-info/METADATA',
                       'Name: controlplane-core\nVersion: 0.1.2\n')
        wheel.writestr(f'{namespace}/__init__.py', b'')
    with pytest.raises(ValueError, match='Hosted implementation'):
        audit.wheels(tmp_path)


@pytest.mark.parametrize('requirement', ['stripe', 'controlplane-billing', 'payment_service'])
def test_provider_requirement_is_rejected(requirement):
    metadata = f'Name: controlplane-core\nRequires-Dist: {requirement}>=1\n'.encode()
    with pytest.raises(ValueError, match='Hosted dependency'):
        audit.check_member('controlplane_core-0.1.2.dist-info/METADATA', metadata)


def test_owner_provider_configuration_is_rejected():
    with pytest.raises(ValueError, match='Provider implementation'):
        audit.check_member('controlplane_api/config.json', b'{"provider": "stripe"}')


def test_plain_text_gzip_names_keep_bytes_visible_to_scanner(tmp_path):
    plain = tmp_path / 'builtins.7.gz'
    plain.write_bytes(b'plain alternatives record')
    real = tmp_path / 'archive.gz'
    real.write_bytes(b'\x1f\x8bcompressed')
    audit.normalize_scan_names(tmp_path)
    assert (tmp_path / 'builtins.7.scan-text').read_bytes() == b'plain alternatives record'
    assert real.read_bytes() == b'\x1f\x8bcompressed'


def test_final_image_notice_inventory_and_bytes_are_verified(tmp_path):
    import hashlib
    (tmp_path / 'LICENSE').write_text('owner terms')
    (tmp_path / 'NOTICE').write_text('owner attribution')
    directory = tmp_path / 'third-party/example'
    directory.mkdir(parents=True)
    (directory / 'LICENSE').write_bytes(b'upstream terms')
    rows = [{'name': 'example', 'version': '1.0', 'texts': {
        'LICENSE': {'file': 'LICENSE', 'sha256': hashlib.sha256(b'upstream terms').hexdigest()}}}]
    (tmp_path / 'third-party/index.json').write_text(json.dumps(rows))
    audit.verify_notice_bundle(tmp_path, [{'name': 'example', 'version': '1.0'}])
    with pytest.raises(ValueError, match='inventory'):
        audit.verify_notice_bundle(tmp_path, [{'name': 'example', 'version': '2.0'}])
    (directory / 'LICENSE').write_bytes(b'altered terms')
    with pytest.raises(ValueError, match='bytes'):
        audit.verify_notice_bundle(tmp_path, [{'name': 'example', 'version': '1.0'}])
