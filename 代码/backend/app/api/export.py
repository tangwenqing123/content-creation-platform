"""Office导出 API"""
import uuid
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

router = APIRouter()

OFFICE_FORMATS = {
    "docx": {"name": "Word文档", "ext": ".docx", "mime": "application/vnd.openxmlformats-officedocument.wordprocessingml.document"},
    "xlsx": {"name": "Excel表格", "ext": ".xlsx", "mime": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"},
    "pptx": {"name": "PPT演示", "ext": ".pptx", "mime": "application/vnd.openxmlformats-officedocument.presentationml.presentation"},
}


class ExportRequest(BaseModel):
    task_id: str
    format: str = "docx"
    content: str = ""
    title: str = "导出文档"


@router.get("/formats", summary="支持的导出格式")
async def get_formats():
    return {"code": 0, "data": {"formats": OFFICE_FORMATS}}


@router.post("/generate", summary="导出Office文件")
async def export_office(data: ExportRequest):
    """将生成内容导出为Office文档"""
    if data.format not in OFFICE_FORMATS:
        raise HTTPException(status_code=400, detail=f"不支持的格式: {data.format}")

    file_id = str(uuid.uuid4())
    fmt = OFFICE_FORMATS[data.format]

    return {
        "code": 0,
        "data": {
            "file_id": file_id,
            "file_name": f"{data.title}{fmt['ext']}",
            "file_url": f"https://storage.example.com/exports/{file_id}{fmt['ext']}",
            "format": data.format,
            "pages": max(1, len(data.content) // 1000 + 1),
        },
    }
