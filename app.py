"""Desktop interface. Open with python app.py."""
import tkinter as tk
from tkinter import ttk, filedialog
from tkinter.scrolledtext import ScrolledText
from concurrent.futures import ThreadPoolExecutor
from demo import analyse, read_pages

def main():
    window=tk.Tk()
    window.title("Public policy PDF assistant")
    window.geometry("820x620")
    frame=ttk.Frame(window,padding=16)
    frame.pack(fill="both",expand=True)
    pdf=tk.StringVar()
    first,last=tk.StringVar(value="1"),tk.StringVar(value="3")
    term=tk.StringVar()
    qwen=tk.BooleanVar()
    def browse():
        chosen=filedialog.askopenfilename(filetypes=[("PDF documents","*.pdf")])
        if chosen:pdf.set(chosen)
    ttk.Button(frame,text="Open PDF",command=browse).pack(anchor="w")
    ttk.Label(frame,textvariable=pdf,wraplength=740).pack(anchor="w")
    controls=ttk.Frame(frame);controls.pack(fill="x",pady=12)
    for label,var,width in [('First page',first,4),('Last page',last,4),('Acronym (optional)',term,12)]:
        ttk.Label(controls,text=label).pack(side="left")
        ttk.Entry(controls,textvariable=var,width=width).pack(side="left",padx=5)
    ttk.Checkbutton(frame,text="Include local Qwen pilot draft",variable=qwen).pack(anchor="w")
    output=ScrolledText(frame,wrap="word")
    worker=ThreadPoolExecutor(max_workers=1)
    def show(message):
        output.delete("1.0","end");output.insert("end",message)
    def run():
        if not pdf.get():show("Choose a public procurement or policy PDF first.");return
        try: start,end=int(first.get()),int(last.get())
        except ValueError:show("Enter whole page numbers.");return
        path,target,use_model=pdf.get(),term.get().strip() or None,qwen.get()
        button.state(["disabled"]);show("Reading selected pages…")
        future=worker.submit(lambda:analyse(read_pages(path,start,end),target,use_model))
        def finish():
            if not future.done():window.after(150,finish);return
            try:show(future.result())
            except Exception as error:show(str(error))
            button.state(["!disabled"])
        finish()
    button=ttk.Button(frame,text="Generate",command=run)
    button.pack(anchor="w",pady=8);output.pack(fill="both",expand=True)
    window.mainloop()
    worker.shutdown(wait=False,cancel_futures=True)
if __name__=='__main__':main()
