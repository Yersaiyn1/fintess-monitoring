from datetime import date, datetime, timedelta, timezone
import secrets

import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.api import middleware
from app.core.security import create_access_token, hash_password
from app.models.access_log import AccessLog
from app.models.trainer import Trainer
from app.models.trainer_access import TrainerAccess
from app.models.user import User

URL = '/api/v1/access-history'


def auth(identifier, role='member'):
    return {'Authorization': 'Bearer ' + create_access_token(identifier, role=role)}


async def seed(db):
    a = User(full_name='Alice', birth_date=date(2000, 1, 1), email='a@example.com')
    b = User(full_name='Bob', birth_date=date(2000, 1, 1), email='b@example.com')
    trainer = Trainer(full_name='Coach Kim', qualification_reference='TEST-1',
                      email='coach@example.com', password_hash=hash_password(secrets.token_urlsafe(24)), training_focus='Strength')
    other = Trainer(full_name='Coach Lee', qualification_reference='TEST-2')
    db.add_all([a, b, trainer, other])
    await db.flush()
    ids = a.user_id, b.user_id, trainer.trainer_id, other.trainer_id
    await db.commit()
    return ids


@pytest.mark.asyncio
async def test_history_requires_member(client, db_session):
    _, _, tid, _ = await seed(db_session)
    assert (await client.get(URL)).status_code == 401
    assert (await client.get(URL, headers=auth(tid, 'trainer'))).status_code == 401


@pytest.mark.asyncio
async def test_history_scope_filters_pagination(client, db_session):
    a, b, tid, other = await seed(db_session)
    for uid, coach, day, result in [(a, tid, 1, 'GRANTED'), (a, other, 2, 'DENIED'), (b, tid, 3, 'GRANTED')]:
        db_session.add(AccessLog(user_id=uid, trainer_id=coach, endpoint=f'/api/v1/trainer/members/{uid}/progress',
                                 accessed_at=datetime(2026, 1, day, 12, tzinfo=timezone.utc), result=result))
    await db_session.commit()
    response = await client.get(URL, headers=auth(a), params={'user_id': b})
    assert response.status_code == 200
    assert [x['trainer_name'] for x in response.json()['items']] == ['Coach Lee', 'Coach Kim']
    response = await client.get(URL, headers=auth(a), params={'trainer': 'kim', 'from_date': '2026-01-01', 'to_date': '2026-01-01', 'result': 'GRANTED'})
    assert response.status_code == 200
    assert len(response.json()['items']) == 1
    assert response.json()['items'][0]['trainer_name'] == 'Coach Kim'
    response = await client.get(URL, headers=auth(a), params={'limit': 1})
    assert response.json()['has_more'] is True
    response = await client.get(URL, headers=auth(a), params={'limit': 1, 'offset': 1})
    assert response.json()['has_more'] is False
    assert response.json()['items'][0]['trainer_name'] == 'Coach Kim'
    assert len((await client.get(URL, headers=auth(b))).json()['items']) == 1
    assert (await client.get(URL, headers=auth(a), params={'from_date':'2026-01-02','to_date':'2026-01-01'})).status_code == 422


@pytest.mark.asyncio
async def test_empty_history(client, db_session):
    a, _, _, _ = await seed(db_session)
    response = await client.get(URL, headers=auth(a))
    assert response.status_code == 200
    assert response.json() == {'items': [], 'has_more': False}


@pytest.mark.asyncio
async def test_real_access_log(client, db_session, db_engine, monkeypatch):
    monkeypatch.setattr(middleware, 'AsyncSessionLocal', async_sessionmaker(db_engine, expire_on_commit=False))
    a, b, tid, _ = await seed(db_session)
    today = date.today()
    db_session.add(TrainerAccess(user_id=a, trainer_id=tid, access_start=today-timedelta(days=2), access_end=today+timedelta(days=20)))
    await db_session.commit()
    headers = auth(tid, 'trainer')
    assert (await client.get(f'/api/v1/trainer/members/{a}/progress', headers=headers)).status_code == 200
    assert (await client.get(f'/api/v1/trainer/members/{a}/readings', headers=headers)).status_code == 200
    assert (await client.get(f'/api/v1/trainer/members/{b}/readings', headers=headers)).status_code == 403
    rows = (await client.get(URL, headers=auth(a))).json()['items']
    assert len(rows) == 2
    assert {row['action'] for row in rows} == {'Viewed progress', 'Viewed readings'}
    assert all(row['result'] == 'GRANTED' for row in rows)
    rows = (await client.get(URL, headers=auth(b))).json()['items']
    assert len(rows) == 1 and rows[0]['result'] == 'DENIED'
