"""Heavy CPU work (the all-entries Excel) runs in its own helper process, so the website stays quick for everyone while a file is made.
One file at a time; each helper ends with its job, so its memory goes back and nothing is left running."""
import asyncio
import multiprocessing
import os
import threading
import time

from fastapi import HTTPException

_gate = asyncio.Semaphore(1)
WAIT_FOR_TURN = 45   # seconds a file may wait for the one before it; then a clear "try again" instead of a timed-out page


def _watch_parent(parent):
    def watch():
        while os.getppid() == parent:
            time.sleep(2)
        os._exit(0)   # the server went away: this helper must not stay behind
    threading.Thread(target=watch, daemon=True).start()


def _helper(conn, parent, fn, args):
    _watch_parent(parent)
    try:
        conn.send((True, fn(*args)))
    except Exception as error:   # noqa: BLE001  the server raises it as its own error
        conn.send((False, f"{type(error).__name__}: {error}"))
    finally:
        conn.close()


async def run(fn, *args):
    try:
        await asyncio.wait_for(_gate.acquire(), WAIT_FOR_TURN)
    except TimeoutError:
        raise HTTPException(503, "Another big file is being made right now. Please try again in a minute.") from None
    try:
        return await _make(fn, args)
    finally:
        _gate.release()


async def _make(fn, args):
    ctx = multiprocessing.get_context("spawn")
    mine, theirs = ctx.Pipe(duplex=False)
    proc = ctx.Process(target=_helper, args=(theirs, os.getpid(), fn, args), daemon=True)
    proc.start()
    theirs.close()
    answered = False
    try:
        ok, value = await asyncio.to_thread(mine.recv)
        answered = True
    except EOFError:   # the helper stopped (e.g. out of memory)
        raise HTTPException(503, "The file could not be made just now. Please try again in a minute.") from None
    finally:
        if not answered and proc.is_alive():
            proc.kill()   # the person left or the helper failed: stop the work now
        await asyncio.to_thread(proc.join, 10)
        if proc.is_alive():
            proc.kill()
        mine.close()
    if not ok:
        raise RuntimeError(value)
    return value


# ── Jobs (they run inside the helper) ──

def _book(docs, label):
    import data_workbook
    company = (docs.get("companies") or [{}])[0]
    return data_workbook.build(docs, company, label), company.get("code", "company")


def live_book(cid, label):
    """Every record of the company read now (the same lists a backup copies), as the readable Excel."""
    from pymongo import MongoClient

    import data_workbook
    from backup_format import copied
    unused = data_workbook.SKIP - {"companies"}   # lists the Excel never shows: not read at all
    client = MongoClient(os.environ["MONGO_URL"])
    try:
        db = client[os.environ["DB_NAME"]]
        docs = {}
        for name in copied(db.list_collection_names()):
            if name in unused:
                continue
            rows = list(db[name].find({"id": cid} if name == "companies" else {"company_id": cid}))
            if rows:
                docs[name] = rows
        return _book(docs, label)
    finally:
        client.close()


def backup_book(plain, label):
    """A backup file's records (already checked and opened by the server), as the readable Excel."""
    import data_workbook
    from backup_format import unpack
    return _book(unpack(plain, skip=data_workbook.SKIP - {"companies"})[1], label)
