import asyncio
import os

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import StreamingResponse

from excel import create_excel
from processor import process_file

router = APIRouter()

_semaphore = asyncio.Semaphore(2)

_ALLOWED_EXTENSIONS = {".txt"}


@router.post("/public/report/export")
async def export_report(file: UploadFile = File(...)):
    _, ext = os.path.splitext(file.filename or "")
    if ext.lower() not in _ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail="Разрешены только .txt файлы")

    loop = asyncio.get_running_loop()

    try:
        async with _semaphore:
            global_count, line_counts = await loop.run_in_executor(
                None, process_file, file.file
            )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка обработки файла: {e}")

    excel_stream = create_excel(global_count, line_counts)

    return StreamingResponse(
        excel_stream,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=report.xlsx"},
    )