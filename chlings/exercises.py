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
        setup = self.path / "setup.sql"
        if setup.exists() and re.search(r"FUNCTION file\(", setup.read_text(encoding="utf-8")):
            out.append("the file is on the client side, in the container that `lings client` runs in, at the "
                       "path given above. The Cloud server can't open it, so file() fails in `lings client`. "
                       "To look at the file, use file() in `lings local`.")
        return out

    def hint(self, i: int, cloud: bool) -> str:
        h = self.hints[i]
        if cloud and "file(" in h and "http" not in h:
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
        ch.run(p.read_text(encoding="utf-8"), timeout=3600)


def load_all() -> list[Exercise]:
    out = []
    for d in sorted(p for p in EX_DIR.iterdir() if p.is_dir() and (p / "exercise.toml").exists()):
        meta = tomllib.loads((d / "exercise.toml").read_text(encoding="utf-8"))
        ex_id, slug = d.name.split("-", 1)
        db = meta.get("database", f"ex{ex_id}")
        out.append(Exercise(
            id=ex_id, slug=slug, title=meta["title"], objective=meta["objective"],
            difficulty=int(meta.get("difficulty", 1)), db=db,
            databases=meta.get("databases", [db]), task=meta["task"].strip(),
            hints=[h.strip() for h in meta.get("hints", [])], path=d,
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
