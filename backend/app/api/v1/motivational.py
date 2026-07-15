from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.deps import DbSession, require_feature
from app.models.motivational import MotivationalPhrase
from app.models.user import User
from app.schemas.motivational import MotivationalPhraseIn, MotivationalPhraseOut
from app.services import motivational as svc

router = APIRouter(tags=["motivational"])

# Igual que warmup/cooldown: parte de la rutina, exige "rutina" desde el día 1.
RoutineUser = Annotated[User, Depends(require_feature("rutina"))]

_NOT_FOUND = HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No encontrado")


@router.get("/motivational-phrases", response_model=list[MotivationalPhraseOut])
def get_phrases(user: RoutineUser, db: DbSession) -> list[MotivationalPhrase]:
    return svc.list_phrases(db, user)


@router.post(
    "/motivational-phrases",
    response_model=MotivationalPhraseOut,
    status_code=status.HTTP_201_CREATED,
)
def post_phrase(
    data: MotivationalPhraseIn, user: RoutineUser, db: DbSession
) -> MotivationalPhrase:
    phrase = svc.add_phrase(db, user, data.frase)
    db.commit()
    return phrase


@router.delete("/motivational-phrases/{phrase_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_phrase(phrase_id: int, user: RoutineUser, db: DbSession) -> None:
    phrase = svc.get_owned_phrase(db, user, phrase_id)
    if phrase is None:
        raise _NOT_FOUND
    svc.delete_phrase(db, phrase)
    db.commit()
