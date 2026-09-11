import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pipeline.character.infrastructure.assemble_characters import *  # noqa: F401,F403

if __name__ == "__main__":
    import runpy
    runpy.run_module(
        "pipeline.character.infrastructure.assemble_characters",
        run_name="__main__",
        alter_sys=True,
    )
