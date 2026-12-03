"""Run with the project root as working directory: %run notebooks/colab_app.py"""
import io
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import ipywidgets as widgets
from IPython.display import clear_output, display
from demo import analyse, read_pages

upload = widgets.FileUpload(accept=".pdf", multiple=False, description="Upload PDF")
first = widgets.IntText(value=1, description="First page")
last = widgets.IntText(value=1, description="Last page")
button = widgets.Button(description="Generate", button_style="primary")
show_model = widgets.Checkbox(value=False, description="Also show Qwen draft")
out = widgets.Output()


def run(_):
    button.disabled = True
    with out:
        clear_output(wait=True)
        try:
            if not upload.value:
                raise ValueError("Upload a public policy or procurement PDF first.")
            files = upload.value
            file = next(iter(files.values())) if isinstance(files, dict) else files[0]
            pdf = io.BytesIO(bytes(file["content"]))
            text = read_pages(pdf, first.value, last.value)
            print(analyse(text, qwen=show_model.value))
        except Exception as error:
            print(f"Could not complete this request: {error}")
        finally:
            button.disabled = False


button.on_click(run)
display(widgets.VBox([
    widgets.HTML("<h3>Public policy PDF assistant</h3>"),
    upload, widgets.HBox([first, last]), show_model, button, out
]))
