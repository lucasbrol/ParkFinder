"""Cria um administrador (ou promove um usuário existente).

    python -m app.cli.create_admin --email admin@exemplo.com --name "Administrador"

A senha é lida da variável PARKFINDER_ADMIN_PASSWORD ou pedida no terminal.
"""
import argparse
import asyncio
import getpass
import os

from app.db.session import SessionLocal, engine
from app.models.user import UserRole
from app.repositories.user_repository import UserRepository
from app.schemas.user import UserCreate
from app.services.auth_service import register_user


async def run(email: str, name: str) -> None:
    async with SessionLocal() as session:
        user = await UserRepository(session).get_by_email(email)
        if user is not None:
            user.role = UserRole.ADMIN.value
            await session.commit()
            print(f"Usuário {email} promovido a administrador.")
        else:
            password = os.environ.get("PARKFINDER_ADMIN_PASSWORD") or getpass.getpass("Senha: ")
            await register_user(
                session, UserCreate(name=name, email=email, password=password), UserRole.ADMIN, require_consent=False
            )
            print(f"Administrador {email} criado.")
    await engine.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--email", required=True)
    parser.add_argument("--name", default="Administrador")
    args = parser.parse_args()
    asyncio.run(run(args.email, args.name))


if __name__ == "__main__":
    main()
