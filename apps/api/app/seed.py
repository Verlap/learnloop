"""Datos de ejemplo: un docente y 3 cursos publicados con sus lecciones.

Es idempotente: si el docente o un curso (por slug) ya existen, no los vuelve a crear.
Uso: python -m app.seed
"""

import asyncio
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.config import Settings
from app.models import Course, Lesson, Level, Role, User

SEED_TEACHER_EMAIL = "docente@learnloop.dev"
# "!" no es un hash válido: nadie puede iniciar sesión con esta cuenta hasta que A2 le asigne
# una contraseña.
UNUSABLE_PASSWORD_HASH = "!"  # noqa: S105 (marcador, no es una contraseña)


@dataclass(frozen=True)
class SeedLesson:
    title: str
    minutes: int
    body_md: str


@dataclass(frozen=True)
class SeedCourse:
    slug: str
    title: str
    summary: str
    level: Level
    lessons: tuple[SeedLesson, ...]


COURSES: tuple[SeedCourse, ...] = (
    SeedCourse(
        slug="react-basico",
        title="React básico",
        summary="Componentes, props, estado y efectos para tu primera interfaz con React.",
        level=Level.beginner,
        lessons=(
            SeedLesson(
                "Qué es React",
                8,
                "## Qué es React\n\n"
                "React es una biblioteca para construir interfaces a partir de **componentes**: "
                "funciones que reciben datos y devuelven lo que se ve en pantalla.\n\n"
                "En lugar de modificar el DOM a mano, describes cómo debe verse la interfaz "
                "para cada estado y React se encarga de actualizarla.",
            ),
            SeedLesson(
                "Componentes y JSX",
                12,
                "## Componentes y JSX\n\n"
                "Un componente es una función que devuelve JSX:\n\n"
                "```jsx\nfunction Saludo() {\n  return <h1>Hola</h1>;\n}\n```\n\n"
                "JSX parece HTML, pero es JavaScript: puedes usar expresiones entre llaves, "
                "como `{nombre}`.",
            ),
            SeedLesson(
                "Props",
                10,
                "## Props\n\n"
                "Las props son los datos que un componente recibe de su padre:\n\n"
                "```jsx\nfunction Saludo({ nombre }) {\n  return <h1>Hola, {nombre}</h1>;\n}\n\n"
                '<Saludo nombre="Ana" />\n```\n\n'
                "Un componente nunca modifica sus props: solo las lee.",
            ),
            SeedLesson(
                "Estado con useState",
                15,
                "## Estado con useState\n\n"
                "El estado son los datos que cambian con el tiempo dentro de un componente.\n\n"
                "```jsx\nconst [cuenta, setCuenta] = useState(0);\n```\n\n"
                "Cada vez que llamas a `setCuenta`, React vuelve a dibujar el componente "
                "con el valor nuevo.",
            ),
            SeedLesson(
                "Efectos con useEffect",
                15,
                "## Efectos con useEffect\n\n"
                "`useEffect` sincroniza el componente con algo externo, como una suscripción "
                "o un temporizador.\n\n"
                "Si el efecto crea algo, devuelve una función de limpieza para deshacerlo "
                "cuando el componente desaparece o el efecto vuelve a correr.",
            ),
        ),
    ),
    SeedCourse(
        slug="python-desde-cero",
        title="Python desde cero",
        summary="Variables, condiciones, bucles y funciones para empezar a programar en Python.",
        level=Level.beginner,
        lessons=(
            SeedLesson(
                "Variables y tipos",
                10,
                "## Variables y tipos\n\n"
                "Una variable guarda un valor con un nombre:\n\n"
                '```python\nnombre = "Ana"\nedad = 30\naltura = 1.65\n```\n\n'
                "Python deduce el tipo de cada valor: texto (`str`), entero (`int`) "
                "o decimal (`float`).",
            ),
            SeedLesson(
                "Condiciones",
                10,
                "## Condiciones\n\n"
                "`if`, `elif` y `else` eligen qué código se ejecuta:\n\n"
                '```python\nif edad >= 18:\n    print("Mayor de edad")\nelse:\n'
                '    print("Menor de edad")\n```\n\n'
                "La indentación marca qué líneas pertenecen a cada bloque.",
            ),
            SeedLesson(
                "Listas y bucles",
                12,
                "## Listas y bucles\n\n"
                "Una lista guarda varios valores en orden, y `for` los recorre uno por uno:\n\n"
                '```python\nfrutas = ["manzana", "pera", "uva"]\nfor fruta in frutas:\n'
                "    print(fruta)\n```",
            ),
            SeedLesson(
                "Funciones",
                12,
                "## Funciones\n\n"
                "Una función agrupa código con un nombre para reutilizarlo:\n\n"
                "```python\ndef area_rectangulo(base, altura):\n    return base * altura\n```\n\n"
                "`return` devuelve el resultado a quien llamó la función.",
            ),
        ),
    ),
    SeedCourse(
        slug="apis-con-fastapi",
        title="APIs con FastAPI",
        summary="Diseña y prueba una API REST con FastAPI, Pydantic y PostgreSQL.",
        level=Level.intermediate,
        lessons=(
            SeedLesson(
                "Tu primera ruta",
                10,
                "## Tu primera ruta\n\n"
                '```python\napp = FastAPI()\n\n@app.get("/health")\nasync def health():\n'
                '    return {"status": "ok"}\n```\n\n'
                "FastAPI convierte el diccionario en JSON y documenta la ruta en `/docs`.",
            ),
            SeedLesson(
                "Parámetros y validación",
                15,
                "## Parámetros y validación\n\n"
                "Los parámetros con tipo se validan solos:\n\n"
                '```python\n@app.get("/courses")\nasync def courses(limit: int = Query(20, ge=1, '
                "le=50)):\n    ...\n```\n\n"
                "Si `limit` no es un entero entre 1 y 50, FastAPI responde 422.",
            ),
            SeedLesson(
                "Modelos con Pydantic",
                15,
                "## Modelos con Pydantic\n\n"
                "Un modelo de Pydantic define la forma de los datos de entrada y salida.\n\n"
                "Usarlo como `response_model` garantiza que la respuesta solo incluya los "
                "campos declarados, aunque el objeto de la base tenga más.",
            ),
            SeedLesson(
                "Base de datos con SQLAlchemy",
                20,
                "## Base de datos con SQLAlchemy\n\n"
                "SQLAlchemy 2 mapea tablas a clases con `Mapped[...]` y permite consultas "
                "asíncronas con `AsyncSession`.\n\n"
                "Las migraciones de Alembic llevan el esquema de la base al mismo estado "
                "que los modelos.",
            ),
            SeedLesson(
                "Manejo de errores",
                12,
                "## Manejo de errores\n\n"
                "Un formato de error único facilita la vida del cliente:\n\n"
                '```json\n{ "code": "NOT_FOUND", "message": "Curso no encontrado." }\n```\n\n'
                "Los *exception handlers* de FastAPI convierten cada error a ese formato.",
            ),
            SeedLesson(
                "Pruebas con pytest",
                18,
                "## Pruebas con pytest\n\n"
                "Con `httpx.AsyncClient` y `ASGITransport` se prueban las rutas sin levantar "
                "un servidor.\n\n"
                "Si cada prueba corre dentro de una transacción que se revierte, ninguna deja "
                "datos para la siguiente.",
            ),
        ),
    ),
)


async def _get_or_create_teacher(session: AsyncSession) -> User:
    teacher = await session.scalar(select(User).where(User.email == SEED_TEACHER_EMAIL))
    if teacher is None:
        teacher = User(
            email=SEED_TEACHER_EMAIL,
            password_hash=UNUSABLE_PASSWORD_HASH,
            name="Equipo LearnLoop",
            role=Role.teacher,
        )
        session.add(teacher)
        await session.flush()
    return teacher


async def seed(session: AsyncSession) -> None:
    """Crea lo que falte de los datos de ejemplo y confirma la transacción."""
    teacher = await _get_or_create_teacher(session)
    for data in COURSES:
        exists = await session.scalar(select(Course.id).where(Course.slug == data.slug))
        if exists is not None:
            continue
        course = Course(
            slug=data.slug,
            title=data.title,
            summary=data.summary,
            level=data.level,
            published=True,
            teacher_id=teacher.id,
        )
        session.add(course)
        await session.flush()
        session.add_all(
            Lesson(
                course_id=course.id,
                position=position,
                title=lesson.title,
                minutes=lesson.minutes,
                body_md=lesson.body_md,
            )
            for position, lesson in enumerate(data.lessons, start=1)
        )
    await session.commit()


async def _main() -> None:
    settings = Settings()
    engine = create_async_engine(settings.database_url)
    async with async_sessionmaker(engine, expire_on_commit=False)() as session:
        await seed(session)
    await engine.dispose()
    print(f"Seed listo: {len(COURSES)} cursos de ejemplo.")


if __name__ == "__main__":
    asyncio.run(_main())
