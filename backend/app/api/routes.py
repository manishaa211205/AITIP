from fastapi import APIRouter, UploadFile, File, HTTPException
from app.schemas import URLRequest, MessageRequest, FeedbackRequest, IndicatorRequest, ScanResponse
from app.services.orchestrator import scan_url, scan_message, scan_file, scan_qr, graph
from app.adaptive.memory import add_feedback
from app.intelligence.kb import add_indicator, list_recent
from app.config import settings

router=APIRouter(prefix='/api/v1')

@router.post('/scan/url',response_model=ScanResponse)
def url_scan(req:URLRequest): return scan_url(req.url)

@router.post('/scan/message',response_model=ScanResponse)
def message_scan(req:MessageRequest): return scan_message(req.text)

def _read_upload(file:UploadFile):
    limit=settings.AITIP_MAX_UPLOAD_MB*1024*1024
    data=file.file.read(limit+1)
    file.file.seek(0)
    if len(data)>limit: raise HTTPException(413,'File too large')
    return data

@router.post('/scan/file',response_model=ScanResponse)
def file_scan(file:UploadFile=File(...)):
    return scan_file(_read_upload(file),file.filename or 'upload.bin')

@router.post('/scan/qr',response_model=ScanResponse)
def qr_scan(file:UploadFile=File(...)):
    return scan_qr(_read_upload(file),file.filename or 'qr.png')

@router.post('/feedback')
def feedback(req:FeedbackRequest):
    add_feedback(req.scan_id,req.verified_label,req.analyst,req.notes)
    graph.verify_artifact(req.scan_id,req.verified_label)
    return {"status":"recorded","scan_id":req.scan_id,"graph_context_updated":True}

@router.post('/intelligence/indicator')
def indicator(req:IndicatorRequest):
    add_indicator(req.indicator_type,req.value,req.label,req.confidence,req.source,req.verification_status,req.verified_by,req.expires_at)
    return {"status":"stored","eligible_for_fusion":req.verification_status=='verified'}

@router.get('/scans/recent')
def recent(limit:int=50): return {"items":list_recent(min(max(limit,1),500))}

@router.get('/graph/summary')
def graph_summary(): return graph.summary()
