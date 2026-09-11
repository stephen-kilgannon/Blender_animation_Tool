import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pipeline.render.infrastructure.render_scenes import *  # noqa: F401,F403
from pipeline.render.infrastructure.render_scenes import main

if __name__ == "__main__":
    main()
