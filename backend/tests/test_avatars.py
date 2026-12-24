"""Private root avatar API contracts. Workers are local fakes: no photo or AI requests."""
import base64
import json
import time
from pathlib import Path
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.routers import avatars

PNG = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+a9V8AAAAASUVORK5CYII=')


def photo(raw=PNG, media='image/png'):
    return f'data:{media};base64,' + base64.b64encode(raw).decode('ascii')


@pytest.fixture
def avatar_api(monkeypatch, tmp_path):
    root = tmp_path / 'avatar-jobs'
    root.mkdir()
    monkeypatch.setattr(avatars, 'JOBS_ROOT', root)
    for key in ('OPENAI_API_KEY', 'KYLE_INTERVIEW_URL'):
        monkeypatch.delenv(key, raising=False)
    calls = []
    fail = [False]

    def build(folder, media, settings):
        assert folder.is_relative_to(root)
        assert (folder / 'upload').read_bytes() == PNG
        calls.append((folder, media))
        for name, body in {'avatar.glb': b'glTF-fixture', 'preview.png': PNG,
                           'reference.png': b'private-derived-image',
                           'avatar.blend': b'private-source-project'}.items():
            (folder / name).write_bytes(body)
        if fail[0]:
            raise RuntimeError('private worker diagnostic')
        return {'image_model': 'fixture-local'}

    monkeypatch.setattr(avatars, 'load_worker', lambda: (build, {}))
    with TestClient(app) as client:
        yield client, root, calls, fail


def start(client, **overrides):
    payload = {'id': str(uuid4()), 'photo': photo(), 'consent': True}
    payload.update(overrides)
    response = client.post('/api/avatars', json=payload)
    return response, payload['id']


def finished(client, job_id):
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        response = client.get(f'/api/avatars/{job_id}')
        assert response.status_code == 200, response.text
        body = response.json()
        if body['status'] in ('ready', 'failed'):
            return body
        time.sleep(.01)
    pytest.fail('The injected local avatar worker did not finish')


def test_ready_job_is_private_and_keeps_only_served_outputs(avatar_api):
    client, root, calls, _ = avatar_api
    response, job_id = start(client)
    assert response.status_code == 202, response.text
    assert 'httponly' in response.headers['set-cookie'].lower()
    state = finished(client, job_id)
    assert state['status'] == 'ready'
    assert state['jobId'] == job_id
    assert len(calls) == 1
    folder = avatars.folder_for(job_id)
    assert folder.resolve().parent == root.resolve()
    assert not any((folder / name).exists() for name in ('upload', 'reference.png', 'avatar.blend'))
    assert set(p.name for p in folder.iterdir()) <= {'status.json', 'avatar.glb', 'preview.png'}
    for field, name in [('modelUrl', 'avatar.glb'), ('previewUrl', 'preview.png')]:
        assert state[field] == f'/api/avatars/{job_id}/{name}'
        artifact = client.get(state[field])
        assert artifact.status_code == 200
        assert artifact.headers.get('cache-control') == 'no-store'
    serialized = json.dumps(state)
    assert 'owner' not in serialized and 'sha256' not in serialized
    with TestClient(app) as stranger:
        assert stranger.get(f'/api/avatars/{job_id}').status_code in (403, 404)
        for field in ('modelUrl', 'previewUrl'):
            assert stranger.get(state[field]).status_code in (403, 404)
        assert stranger.post('/api/avatars', json={'id': job_id, 'photo': photo(), 'consent': True}).status_code in (403, 404, 409)


def test_failed_job_also_cleans_source_and_partial_outputs(avatar_api):
    client, _, _, fail = avatar_api
    fail[0] = True
    response, job_id = start(client)
    assert response.status_code == 202, response.text
    state = finished(client, job_id)
    assert state['status'] == 'failed'
    folder = avatars.folder_for(job_id)
    assert set(p.name for p in folder.iterdir()) == {'status.json'}
    assert not state.get('modelUrl') and not state.get('previewUrl')
    assert 'private worker diagnostic' not in json.dumps(state)
    assert client.get(f'/api/avatars/{job_id}/avatar.glb').status_code == 404


@pytest.mark.parametrize('value', [
    'not-a-data-url',
    'data:image/png;base64,%%%not-base64%%%',
    photo(b'not an image'),
    photo(PNG, 'text/plain'),
])
def test_rejects_malformed_photos_before_worker(avatar_api, value):
    client, root, calls, _ = avatar_api
    response, _ = start(client, photo=value)
    assert response.status_code in (400, 415, 422), response.text
    assert not calls
    assert not list(root.iterdir())


def test_rejects_oversize_photo_before_worker(avatar_api):
    client, root, calls, _ = avatar_api
    response, _ = start(client, photo=photo(PNG + b'x' * (5 * 1024 * 1024)))
    assert response.status_code == 413, response.text
    assert not calls and not list(root.iterdir())


def test_requires_explicit_processing_consent(avatar_api):
    client, root, calls, _ = avatar_api
    response, _ = start(client, consent=False)
    assert response.status_code in (400, 422)
    assert not calls and not list(root.iterdir())


@pytest.mark.parametrize('job_id', ['../private', 'not-a-uuid', '..\\private'])
def test_rejects_untrusted_job_paths(avatar_api, job_id):
    client, root, calls, _ = avatar_api
    response, _ = start(client, id=job_id)
    assert response.status_code in (400, 404, 422)
    assert not calls and not list(root.iterdir())


def test_only_public_artifact_allowlist_is_served(avatar_api):
    client, _, _, _ = avatar_api
    response, job_id = start(client)
    assert response.status_code == 202
    finished(client, job_id)
    for tail in ('upload', 'status.json', 'reference.png', 'avatar.blend',
                 '../status.json', '%2e%2e%2fstatus.json', 'avatar.glb/../../status.json'):
        response = client.get(f'/api/avatars/{job_id}/{tail}')
        assert response.status_code in (400, 404, 422), tail
        assert b'private-source-project' not in response.content


def test_compatible_body_choice_is_retained_without_running_real_worker(avatar_api):
    from app.avatars.bodies import compatible_bodies
    client, _, _, _ = avatar_api
    choice=compatible_bodies()[0].stem
    response, job_id=start(client,bodyId=choice)
    assert response.status_code==202,response.text
    assert finished(client,job_id)['bodyId']==choice


def test_invalid_body_choice_is_rejected_before_worker(avatar_api):
    client, root, calls, _=avatar_api
    response, _=start(client,bodyId='../untrusted-body')
    assert response.status_code==400,response.text
    assert not calls and not list(root.iterdir())


@pytest.mark.parametrize('gender,presentation', [('man', 'masculine'), ('woman', 'feminine')])
def test_body_follows_chosen_gender(gender, presentation):
    from app.avatars.bodies import presentations, select_body
    assert {presentations()[select_body(gender=gender).stem] for _ in range(60)} == {presentation}


def test_unexpected_gender_still_selects_a_body():
    from app.avatars.bodies import select_body
    assert select_body(gender=['man']).is_file()
