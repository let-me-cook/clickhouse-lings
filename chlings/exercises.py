"""Exercise discovery, setup and checking."""
from __future__ import annotations

import importlib.util
import re
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from . import ch, engine
from .checks import CheckFailed, Ctx

ROOT = Path(__file__).resolve().parent.parent
EX_DIR = ROOT / "exercises"
SOL_DIR = ROOT / "solutions"


_IN_CONTAINER = re.compile(r"\b(?:inside|in)\s+the\s+(?:server\s+)?container(?:\s+where\s+clickhouse-client\s+runs)?\b")


_FILE_PATH = re.compile(re.escape(engine.CONTAINER_FILES) + r"/(ex\d\d/[\w.]+)")
_READABLE_AS = re.compile(r"readable\s+as\s+`url\([^`]*`")


def localize(text: str) -> str:
    """Point exercise texts and solutions at where the files are for this target."""
    if engine.NATIVE:
        text = _IN_CONTAINER.sub("on this machine", text)
    if not engine.CLOUD:
        return text
    # Files that are online become a URL; for the others `lings client` starts in their folder.
    text = _FILE_PATH.sub(lambda m: engine.public_url(m[1]) or m[1], text)
    return _READABLE_AS.sub("readable with the `url()` table function", engine.use_public_files(text))


@dataclass
class Exercise:
    id: str
    slug: str
    title: str
    objective: str
    difficulty: int
    db: str
    databases: list[str]
    task: str
    hints: list[str]
    path: Path
    points: int = 0
    tags: list[str] = field(default_factory=list)
    cloud_note: str = ""

    @property
    def name(self) -> str:
        return f"{self.id}-{self.slug}"

    @property
    def group(self) -> str:
        return self.objective.split(".")[0]

    @property
    def solution_dir(self) -> Path:
        return SOL_DIR / self.name

    @property
    def cloud_notes(self) -> list[str]:
        """What to know when solving this exercise on ClickHouse Cloud."""
        out = [self.cloud_note] if self.cloud_note else []
        if self.files_online:
            out.append("the file is online, so your service can read it directly with the url() table function. "
                       "You can do everything in `lings client` or the SQL console.")
        elif self.files:
            side = f"in {engine.USER_FILES}" if engine.NATIVE else "in the container that `lings client` runs in"
            out.append(f"this exercise is about sending a file from your side to the server. The file is {side}. "
                       "`lings client` starts in that folder, so the short path above works as it is. The server "
                       "can't open the file, so file() only works in `lings local`, to look at it.")
        return out

    @property
    def files(self) -> list[str]:
        """Exercise files that setup.sql writes, such as 'ex13/customers.csv'."""
        setup = self.path / "setup.sql"
        return re.findall(r"FUNCTION file\('([^']+)'", setup.read_text(encoding="utf-8")) if setup.exists() else []

    @property
    def files_online(self) -> bool:
        return bool(self.files) and all(engine.public_url(f) for f in self.files)

    def hint(self, i: int) -> str:
        h = self.hints[i]
        if self.files_online:
            return re.sub(r"\bfile\(", "url(", h).replace("/table-functions/file", "/table-functions/url")
        if engine.CLOUD and "file(" in h and "http" not in h:
            h += ("\n\nOn Cloud, use file() only to explore, in `lings local`. To load, let clickhouse-client send "
                  "the file (FROM INFILE); the input() table function can reshape rows on the way in.")
        return h

    def reset(self) -> None:
        """Drop the exercise databases and run its setup script."""
        drops = "\n".join(f"DROP DATABASE IF EXISTS `{d}` SYNC;" for d in self.databases)
        ch.run(drops)
        setup = self.path / "setup.sql"
        if setup.exists():
            sql = setup.read_text(encoding="utf-8")
            if sql.strip():
                ch.run_setup(sql, timeout=3600)

    def check(self) -> tuple[bool, list[str], str | None]:
        """Returns (passed, passed_requirements, failure_message)."""
        spec = importlib.util.spec_from_file_location(f"lings_check_{self.id}", self.path / "check.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        ctx = Ctx(self, self.solution_dir)
        try:
            mod.check(ctx)
        except CheckFailed as e:
            return False, ctx.passed, str(e)
        except ch.CHError as e:
            return False, ctx.passed, f"A query failed: {e.short}"
        return True, ctx.passed, None

    def apply_solution(self) -> None:
        """Run the reference solution (used only by tools/verify.py; output is discarded)."""
        cloud = self.solution_dir / "solution.cloud.sql"
        p = cloud if engine.CLOUD and cloud.exists() else self.solution_dir / "solution.sql"
        ch.run(localize(p.read_text(encoding="utf-8")), timeout=3600)


def load_all() -> list[Exercise]:
    out = []
    for d in sorted(p for p in EX_DIR.iterdir() if p.is_dir() and (p / "exercise.toml").exists()):
        meta = tomllib.loads((d / "exercise.toml").read_text(encoding="utf-8"))
        ex_id, slug = d.name.split("-", 1)
        db = meta.get("database", f"ex{ex_id}")
        out.append(Exercise(
            id=ex_id, slug=slug, title=meta["title"], objective=meta["objective"],
            difficulty=int(meta.get("difficulty", 1)), db=db,
            databases=meta.get("databases", [db]), task=localize(meta["task"].strip()),
            hints=[localize(h.strip()) for h in meta.get("hints", [])], path=d,
            points=int(meta.get("points", meta.get("difficulty", 1))), tags=meta.get("tags", []),
            cloud_note=meta.get("cloud_note", "").strip(),
        ))
    return out


def find(exs: list[Exercise], key: str) -> Exercise | None:
    key = key.strip().lower()
    for e in exs:
        if key in (e.id, e.name, e.slug) or (key.isdigit() and int(key) == int(e.id)):
            return e
    matches = [e for e in exs if e.slug.startswith(key)]
    return matches[0] if len(matches) == 1 else None
