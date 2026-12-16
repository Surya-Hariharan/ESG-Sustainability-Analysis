"""Run all three source notebooks with the Python environment invoking this command."""

import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import nbformat
from jupyter_client import KernelManager
from jupyter_client.kernelspec import KernelSpecManager
from nbclient import NotebookClient

NOTEBOOKS = Path(__file__).resolve().parents[1] / "notebooks"
OUTPUT = NOTEBOOKS.parent / "reports" / "notebooks"
WORKFLOW = ("01_explore_esg_data.ipynb", "02_preprocess_esg_data.ipynb", "03_train_esg_risk_model.ipynb")


def main() -> None:
    executed_notebooks = {}
    with TemporaryDirectory() as directory:
        kernel_dir = Path(directory) / "esg-research"
        kernel_dir.mkdir()
        (kernel_dir / "kernel.json").write_text(json.dumps({
            "argv": [sys.executable, "-m", "ipykernel_launcher", "-f", "{connection_file}"],
            "display_name": "ESG research",
            "language": "python",
        }), encoding="utf-8")
        specs = KernelSpecManager(kernel_dirs=[directory])
        for filename in WORKFLOW:
            print(f"Running {filename}", flush=True)
            notebook = nbformat.read(NOTEBOOKS / filename, as_version=4)
            manager = KernelManager(kernel_name="esg-research", kernel_spec_manager=specs, ip="127.0.0.1")
            client = NotebookClient(notebook, km=manager, timeout=300, resources={"metadata": {"path": str(NOTEBOOKS)}})
            executed_notebooks[filename] = client.execute(cleanup_kc=True)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for filename, executed in executed_notebooks.items():
        nbformat.write(executed, OUTPUT / filename)
    print(f"Executed notebooks saved in {OUTPUT.relative_to(NOTEBOOKS.parent)}")


if __name__ == "__main__":
    main()
