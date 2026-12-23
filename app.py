#!/usr/bin/env python3
"""
웨딩 사진 정리기 - 윈도우 프로그램(.exe) 진입점

  더블클릭           -> 창(GUI)이 열린다
  app.exe 폴더 [옵션] -> wedding_organizer 와 같은 명령줄 모드
  app.exe --selftest 폴더 -> (빌드 검증용) 창을 띄워 해당 폴더를 정리한 뒤 자동 종료
"""

from __future__ import annotations

import io
import os
import queue
import sys
import threading
import traceback
from pathlib import Path


def _app_dir() -> Path:
    """exe 가 있는 폴더 (개발 중에는 이 파일이 있는 폴더)."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def _ensure_std_streams() -> None:
    """창 모드 exe 에서는 stdout/stderr 가 None 이라 print 가 죽는다 -> 로그 파일로."""
    if sys.stdout is None or sys.stderr is None:
        log = open(_app_dir() / "wedding_organizer.log", "a", encoding="utf-8", buffering=1)
        if sys.stdout is None:
            sys.stdout = log
        if sys.stderr is None:
            sys.stderr = log


class _QueueWriter(io.TextIOBase):
    """print 출력을 GUI 로그창으로 보낸다."""

    def __init__(self, q: queue.Queue):
        self.q = q

    def write(self, s: str) -> int:
        if s:
            self.q.put(("log", s))
        return len(s)

    def flush(self) -> None:
        pass


# ----------------------------------------------------------------- GUI

def run_gui(selftest_dir: Path | None = None) -> int:
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk

    import photo_sorter as ps
    import wedding_organizer as wo

    root = tk.Tk()
    root.title("웨딩 사진 정리기")
    root.geometry("760x560")
    root.minsize(640, 460)

    src_var = tk.StringVar()
    out_var = tk.StringVar()
    names_var = tk.StringVar(value="")
    gap_var = tk.StringVar(value="5")
    burst_var = tk.StringVar(value="1.5")
    move_var = tk.BooleanVar(value=False)
    status_var = tk.StringVar(value="사진 폴더를 선택하세요.")
    q: queue.Queue = queue.Queue()
    state = {"running": False, "exit_code": 0}

    frm = ttk.Frame(root, padding=12)
    frm.pack(fill="both", expand=True)
    frm.columnconfigure(1, weight=1)

    def pick_src():
        d = filedialog.askdirectory(title="사진 폴더 선택")
        if d:
            src_var.set(d)
            if not out_var.get():
                out_var.set(str(Path(d) / "organized"))

    def pick_out():
        d = filedialog.askdirectory(title="결과 폴더 선택")
        if d:
            out_var.set(d)

    ttk.Label(frm, text="사진 폴더").grid(row=0, column=0, sticky="w", pady=3)
    ttk.Entry(frm, textvariable=src_var).grid(row=0, column=1, sticky="ew", padx=6)
    ttk.Button(frm, text="찾아보기", command=pick_src).grid(row=0, column=2)

    ttk.Label(frm, text="결과 폴더").grid(row=1, column=0, sticky="w", pady=3)
    ttk.Entry(frm, textvariable=out_var).grid(row=1, column=1, sticky="ew", padx=6)
    ttk.Button(frm, text="찾아보기", command=pick_out).grid(row=1, column=2)

    ttk.Label(frm, text="장면 이름").grid(row=2, column=0, sticky="w", pady=3)
    ttk.Entry(frm, textvariable=names_var).grid(row=2, column=1, columnspan=2, sticky="ew", padx=6)
    ttk.Label(frm, text="예) 신부대기실,입장,본식,단체,하객   (비워두면 시간으로 이름 붙임)",
              foreground="#666").grid(row=3, column=1, columnspan=2, sticky="w", padx=6)

    opt = ttk.Frame(frm)
    opt.grid(row=4, column=0, columnspan=3, sticky="w", pady=6)
    ttk.Label(opt, text="장면 간격(분)").pack(side="left")
    ttk.Spinbox(opt, from_=1, to=120, increment=1, width=5, textvariable=gap_var).pack(side="left", padx=(4, 16))
    ttk.Label(opt, text="연사 간격(초)").pack(side="left")
    ttk.Spinbox(opt, from_=0.2, to=10, increment=0.1, width=5, textvariable=burst_var).pack(side="left", padx=(4, 16))
    ttk.Checkbutton(opt, text="복사 대신 이동", variable=move_var).pack(side="left")

    btns = ttk.Frame(frm)
    btns.grid(row=5, column=0, columnspan=3, sticky="w", pady=(2, 8))
    btn_preview = ttk.Button(btns, text="미리보기 (장면만 확인)")
    btn_run = ttk.Button(btns, text="정리 시작")
    btn_open = ttk.Button(btns, text="결과 폴더 열기")
    btn_preview.pack(side="left")
    btn_run.pack(side="left", padx=8)
    btn_open.pack(side="left")

    log = tk.Text(frm, height=16, wrap="none", font=("Consolas", 10))
    log.grid(row=6, column=0, columnspan=3, sticky="nsew")
    frm.rowconfigure(6, weight=1)
    sb = ttk.Scrollbar(frm, orient="vertical", command=log.yview)
    sb.grid(row=6, column=3, sticky="ns")
    log.configure(yscrollcommand=sb.set)
    ttk.Label(frm, textvariable=status_var).grid(row=7, column=0, columnspan=3, sticky="w", pady=(6, 0))

    def append_log(text: str):
        # '\r' 은 같은 줄 덮어쓰기(진행률)
        parts = text.split("\r")
        for i, part in enumerate(parts):
            if i > 0:
                log.delete("end-1c linestart", "end-1c")
            log.insert("end", part)
        log.see("end")

    def set_running(on: bool):
        state["running"] = on
        for b in (btn_preview, btn_run):
            b.state(["disabled"] if on else ["!disabled"])

    def start(dry_run: bool):
        if state["running"]:
            return
        src = Path(src_var.get().strip())
        if not src_var.get().strip() or not src.is_dir():
            messagebox.showwarning("웨딩 사진 정리기", "사진 폴더를 선택하세요.")
            return
        try:
            gap = float(gap_var.get())
            burst = float(burst_var.get())
        except ValueError:
            messagebox.showwarning("웨딩 사진 정리기", "간격에는 숫자를 입력하세요.")
            return
        out = Path(out_var.get().strip()) if out_var.get().strip() else src / "organized"
        out_var.set(str(out))
        names = [n.strip() for n in names_var.get().replace("，", ",").split(",") if n.strip()]
        move = move_var.get()
        if move and not dry_run and selftest_dir is None:
            if not messagebox.askyesno("웨딩 사진 정리기",
                                       "원본 사진을 결과 폴더로 '이동'합니다. 계속할까요?"):
                return

        log.delete("1.0", "end")
        status_var.set("분석 중... (처음 실행은 조금 오래 걸릴 수 있어요)")
        set_running(True)

        def work():
            old_out, old_err = sys.stdout, sys.stderr
            sys.stdout = sys.stderr = _QueueWriter(q)
            try:
                photos = wo.organize(src, out, ps.Settings(), scene_gap_min=gap,
                                     burst_gap_s=burst, scene_names=names,
                                     move=move, dry_run=dry_run)
                q.put(("done", (dry_run, len(photos))))
            except Exception:
                q.put(("log", "\n오류가 발생했습니다:\n" + traceback.format_exc()))
                q.put(("error", None))
            finally:
                sys.stdout, sys.stderr = old_out, old_err

        threading.Thread(target=work, daemon=True).start()

    def open_out():
        p = Path(out_var.get().strip())
        if p.is_dir():
            if sys.platform == "win32":
                os.startfile(p)  # type: ignore[attr-defined]
            else:
                import subprocess
                subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", str(p)])
        else:
            messagebox.showinfo("웨딩 사진 정리기", "아직 결과 폴더가 없습니다.")

    btn_preview.configure(command=lambda: start(True))
    btn_run.configure(command=lambda: start(False))
    btn_open.configure(command=open_out)

    def poll():
        try:
            while True:
                kind, payload = q.get_nowait()
                if kind == "log":
                    append_log(payload)
                elif kind == "done":
                    dry, n = payload
                    set_running(False)
                    status_var.set(f"미리보기 완료 ({n}장)" if dry else f"정리 완료 ({n}장)")
                    if selftest_dir is not None:
                        state["log"] = log.get("1.0", "end")
                        root.after(300, root.destroy)
                elif kind == "error":
                    set_running(False)
                    status_var.set("오류가 발생했습니다. 위 로그를 확인하세요.")
                    state["exit_code"] = 2
                    if selftest_dir is not None:
                        state["log"] = log.get("1.0", "end")
                        root.after(300, root.destroy)
        except queue.Empty:
            pass
        root.after(100, poll)

    root.after(100, poll)

    if selftest_dir is not None:
        src_var.set(str(selftest_dir))
        names_var.set("신부대기실,본식,단체")
        root.after(500, lambda: start(False))
        root.after(10 * 60 * 1000, root.destroy)  # 안전장치

    root.mainloop()
    if selftest_dir is not None:
        print(state.get("log", "(자체 테스트가 끝나지 않았습니다)"))
        if "log" not in state:
            return 3
    return state["exit_code"]


# ----------------------------------------------------------------- main

def main() -> int:
    _ensure_std_streams()
    args = sys.argv[1:]
    if args and args[0] == "--selftest":
        return run_gui(Path(args[1]))
    if args:
        import wedding_organizer as wo
        return wo.main(args)
    return run_gui()


if __name__ == "__main__":
    sys.exit(main())
