"""Single entry point: raw data -> processed panel -> features -> model -> figures."""
import pathlib
import subprocess
import sys

import data_prep
import model as model_module
import evaluate


def main():
    print("== [1/5] Building raw data files ==")
    src_dir = pathlib.Path(__file__).parent
    subprocess.run([sys.executable, str(src_dir / "build_raw_dengue.py")], check=True)
    subprocess.run([sys.executable, str(src_dir / "build_raw_demographics.py")], check=True)

    print("\n== [2/5] Pre-processing & integrating data sources ==")
    data_prep.build_panel()

    print("\n== [3/5] Feature engineering ==")
    # (features are built inside model.run(), shown separately here for clarity)

    print("\n== [4/5] Training & walk-forward evaluation ==")
    model_module.run()

    print("\n== [5/5] Generating figures ==")
    evaluate.plot_trends()
    evaluate.plot_predictions()
    evaluate.plot_metrics()
    evaluate.plot_importance()

    print("\nDone. See data/processed/, outputs/metrics/, outputs/figures/.")


if __name__ == "__main__":
    main()
