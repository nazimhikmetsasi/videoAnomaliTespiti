"""GET/POST/DELETE /api/persons -- bilinen kisiler (Asama 15, ASAMA15_PLAN.md SS4.2).

Fotograf bellekte islenir, YALNIZ gomme yazilir. Riza (consent) yoksa kayit yok.
"""

from __future__ import annotations

import numpy as np
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from api.audit import write_audit
from api.auth import require_role
from api.db.models import FaceEmbedding, KnownPerson
from api.db.postgres import get_db
from api.faces import FaceEmbedder, FaceRejected, ModelsMissing, get_embedder
from api.schemas import PersonEmbeddingsOut, PersonOut

router = APIRouter()

MAX_PHOTOS = 5
MAX_PHOTO_BYTES = 10 * 1024 * 1024


def embedder_dep() -> FaceEmbedder:
    try:
        return get_embedder()
    except ModelsMissing as exc:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(exc)) from exc


@router.get("", response_model=list[PersonOut])
def list_persons(db: Session = Depends(get_db),
                 _: dict = Depends(require_role("admin", "operator"))) -> list[PersonOut]:
    rows = db.execute(
        select(KnownPerson, func.count(FaceEmbedding.id))
        .outerjoin(FaceEmbedding, FaceEmbedding.person_id == KnownPerson.id)
        .group_by(KnownPerson.id).order_by(KnownPerson.id)
    ).all()
    return [PersonOut(id=p.id, name=p.name, embedding_count=n, created_at=p.created_at) for p, n in rows]


@router.get("/embeddings", response_model=list[PersonEmbeddingsOut])
def person_embeddings(db: Session = Depends(get_db),
                      _: dict = Depends(require_role("admin", "operator"))) -> list[PersonEmbeddingsOut]:
    """Goru istemcisi (vision/settings_client.py) galeriyi buradan ceker."""
    people: dict[int, PersonEmbeddingsOut] = {
        p.id: PersonEmbeddingsOut(id=p.id, name=p.name, embeddings=[])
        for p in db.scalars(select(KnownPerson).order_by(KnownPerson.id))
    }
    for person_id, blob in db.execute(
            select(FaceEmbedding.person_id, FaceEmbedding.embedding).order_by(FaceEmbedding.id)):
        if person_id in people:
            people[person_id].embeddings.append(np.frombuffer(blob, dtype=np.float32).tolist())
    return list(people.values())


@router.post("", response_model=PersonOut, status_code=status.HTTP_201_CREATED)
async def create_person(
    name: str = Form(...), consent: bool = Form(False),
    photos: list[UploadFile] = File(...),
    db: Session = Depends(get_db), user: dict = Depends(require_role("admin")),
    embedder: FaceEmbedder = Depends(embedder_dep),
) -> PersonOut:
    name = name.strip()
    if not name or len(name) > 80:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "ad 1-80 karakter olmali")
    if not consent:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "riza onayi olmadan kisi kaydedilemez")
    if not 1 <= len(photos) <= MAX_PHOTOS:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, f"1-{MAX_PHOTOS} fotograf gerekli")

    good, errors = [], []
    for i, photo in enumerate(photos, 1):
        data = await photo.read(MAX_PHOTO_BYTES + 1)
        try:
            if len(data) > MAX_PHOTO_BYTES:
                raise FaceRejected("fotograf 10 MB'tan buyuk")
            good.append(embedder.embed(data))
        except FaceRejected as exc:
            errors.append(f"fotograf {i}: {exc}")
    if not good:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "; ".join(errors))

    person = KnownPerson(name=name, consent=True, created_by=user["id"])
    db.add(person)
    db.flush()
    for g in good:
        db.add(FaceEmbedding(person_id=person.id, embedding=g.emb.astype(np.float32).tobytes(),
                             face_px=g.face_px))
    write_audit(db, user_id=user["id"], action="create", entity="known_person", entity_id=person.id,
                payload={"name": name, "embeddings": len(good), "rejected": len(errors)})
    db.commit()
    db.refresh(person)
    return PersonOut(id=person.id, name=person.name, embedding_count=len(good),
                     created_at=person.created_at)


@router.delete("/{person_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_person(person_id: int, db: Session = Depends(get_db),
                  user: dict = Depends(require_role("admin"))) -> None:
    person = db.get(KnownPerson, person_id)
    if person is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "kisi bulunamadi")
    write_audit(db, user_id=user["id"], action="delete", entity="known_person", entity_id=person_id,
                payload={"name": person.name})
    db.delete(person)    # gommeler ON DELETE CASCADE ile gider
    db.commit()
