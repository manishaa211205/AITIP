from fastapi.testclient import TestClient
from app.main import app
client=TestClient(app)
def test_health(): assert client.get('/health').status_code==200
def test_url_scan():
    r=client.post('/api/v1/scan/url',json={'url':'http://verify-account.example/login'}); assert r.status_code==200; assert 0<=r.json()['risk_score']<=1; assert 'features' in r.json()['analysis']
def test_message_scan():
    r=client.post('/api/v1/scan/message',json={'text':'URGENT verify your account now http://verify-account.example/login'}); assert r.status_code==200

def test_verified_feedback_updates_graph_context():
    scan=client.post('/api/v1/scan/url',json={'url':'https://feedback-test.example/verify'}).json()
    response=client.post('/api/v1/feedback',json={'scan_id':scan['scan_id'],'verified_label':'malicious','analyst':'test'})
    assert response.status_code==200 and response.json()['graph_context_updated'] is True
