""AITIP Security Dashboard - scan console + threat detail view.

Runs against the FastAPI backend in backend/ (default http://127.0.0.1:8000).
""
import os
import requests
import pandas as pd
import streamlit as st
API = st.sidebar.text_input('AITIP API', os.getenv('AITIP_API', 'http://127.0.0.1:8000'))
st.set_page_config(page_title='AITIP Security Dashboard', layout='wide')

HIGH_RISK_THRESHOLD = 0.70
MEDIUM_RISK_THRESHOLD = 0.40

def api_get(path, timeout=10):
    r = requests.get(API + path, timeout=timeout)
    r.raise_for_status()
    return r.json()


def api_post(path, timeout=30, **kwargs):
    r = requests.post(API + path, timeout=timeout, **kwargs)
    r.raise_for_status()
    return r.json()


def status_for(risk):
    if risk >= HIGH_RISK_THRESHOLD:
        return 'HIGH'
    if risk >= MEDIUM_RISK_THRESHOLD:
        return 'MEDIUM'
    return 'SAFE'


def type_label(artifact_type):
    return {'url': 'URL', 'message': 'SMS', 'file': 'File', 'qr': 'QR'}.get(
        (artifact_type or '').lower(), (artifact_type or '—').upper())


def normalize_recent(items):
    ""Map /scans/recent rows onto the dashboard table schema.""
    rows = []
    for item in items:
        risk = float(item.get('risk') or 0.0)
        rows.append({
            'Time': pd.to_datetime(item.get('created_at'), unit='s').strftime('%I:%M %p')
                    if item.get('created_at') else '—',
            'Type': type_label(item.get('artifact_type')),
            'Indicator': item.get('indicator_key') or item.get('scan_id') or '',
            'Risk': round(risk, 2),
            'Status': status_for(risk),
            '_scan_id': item.get('scan_id'),
            '_kind': item.get('artifact_type'),
        })
    return rows

def render_metrics(rows):
    total = len(rows)
    threats = sum(1 for r in rows if r['Status'] in ('HIGH', 'MEDIUM'))
    high = sum(1 for r in rows if r['Status'] == 'HIGH')
    safe = sum(1 for r in rows if r['Status'] == 'SAFE')
    c1, c2, c3, c4 = st.columns(4)
    c1.metric('Total Scans', total)
    c2.metric('Threats Detected', threats)
    c3.metric('High Risk', high)
    c4.metric('Safe', safe)


def render_explanation(explanation):
    if not explanation:
        st.info('No evidence items were returned for this scan.')
        return
    icons = {'risk+': '🔴', 'risk-': '🟢', 'context': '🔵'}
    for item in explanation:
        icon = icons.get(item.get('impact', 'context'), '🔵')
        st.markdown(f"{icon} **{item.get('feature', 'feature')}** — {item.get('detail', '')}")


def render_graph_context(scan_id, kind):
    try:
        summary = api_get('/api/v1/graph/summary')
    except Exception:
        summary = None
    if summary:
        st.caption(f"Graph holds {summary.get('nodes', 0)} nodes and {summary.get('edges', 0)} edges.")
    kind_label = (kind or 'artifact').capitalize()
    st.markdown(f"{kind_label} → indicator → campaign")
    st.code(f"{kind or 'artifact'}:{scan_id or '—'}", language=None)


def record_feedback(scan_id, label, analyst):
    result = api_post('/api/v1/feedback', json={
        'scan_id': scan_id,
        'verified_label': label,
        'analyst': analyst or None,
    })
    st.success(f"Recorded **{label}** for scan `{scan_id}`. Graph context updated.")
    st.json(result)


def render_threat_details(row):
    scan_id = row['_scan_id']
    st.divider()
    st.subheader('🔎 Threat Details')
    st.caption(f"Scan ID: `{scan_id}` · Type: {row['Type']} · Time: {row['Time']}")

    c1, c2, c3 = st.columns(3)
    c1.metric('Classification', str(row.get('_classification') or row['Status']).title())
    c2.metric('Risk Score', row['Risk'])
    c3.metric('Confidence', row.get('_confidence', '—'))

    st.markdown('#### Evidence')
    render_explanation(row.get('_explanation'))

    st.markdown('#### Graph Context')
    render_graph_context(scan_id, row.get('_kind'))

    st.markdown('#### Explanation')
    st.caption('Model-grounded SHAP / LIME contributions appear under Evidence when a '
               'trained model produced the score.')

    st.markdown('#### Analyst Feedback')
    analyst = st.text_input('Analyst identifier', key=f'analyst_{scan_id}')
    f1, f2 = st.columns(2)
    if f1.button('Verify Threat', key=f'verify_{scan_id}'):
        try:
            record_feedback(scan_id, 'malicious', analyst)
        except Exception as e:
            st.error(e)
    if f2.button('Mark Benign', key=f'benign_{scan_id}'):
        try:
            record_feedback(scan_id, 'benign', analyst)
        except Exception as e:
            st.error(e)

st.title('🛡️ AITIP Security Dashboard')

st.subheader('Scan Console')
tab_url, tab_msg, tab_file, tab_qr = st.tabs(['URL', 'SMS / Message', 'File', 'QR'])

with tab_url:
    url = st.text_input('Scan URL', 'http://verify-account.example/login')
    if st.button('Scan URL', key='scan_url'):
        try:
            st.session_state['last_result'] = api_post('/api/v1/scan/url', json={'url': url})
        except Exception as e:
            st.error(e)

with tab_msg:
    msg = st.text_area('Scan message',
                       'URGENT: verify your account now at http://verify-account.example/login')
    if st.button('Scan Message', key='scan_msg'):
        try:
            st.session_state['last_result'] = api_post('/api/v1/scan/message', json={'text': msg})
        except Exception as e:
            st.error(e)

with tab_file:
    up = st.file_uploader('Static file scan', key='file_up')
    if up and st.button('Scan File', key='scan_file'):
        try:
            st.session_state['last_result'] = api_post(
                '/api/v1/scan/file', files={'file': (up.name, up.getvalue())})
        except Exception as e:
            st.error(e)

with tab_qr:
    qr = st.file_uploader('QR image scan', type=['png', 'jpg', 'jpeg'], key='qr_up')
    if qr and st.button('Scan QR', key='scan_qr'):
        try:
            st.session_state['last_result'] = api_post(
                '/api/v1/scan/qr', files={'file': (qr.name, qr.getvalue())})
        except Exception as e:
            st.error(e)

last = st.session_state.get('last_result')
if last:
    st.divider()
    st.subheader('Latest Result')
    c1, c2, c3 = st.columns(3)
    c1.metric('Risk', last.get('risk_score'))
    c2.metric('Confidence', last.get('confidence'))
    c3.metric('Class', str(last.get('classification', '')).upper())
    st.dataframe(pd.DataFrame(last.get('explanation', [])), use_container_width=True)

st.divider()
st.subheader('Recent Scans')
if st.button('🔄 Refresh scans'):
    try:
        st.session_state['recent'] = api_get('/api/v1/scans/recent?limit=100')['items']
    except Exception as e:
        st.error(e)

recent = st.session_state.get('recent')
if recent is None:
    try:
        recent = api_get('/api/v1/scans/recent?limit=100')['items']
        st.session_state['recent'] = recent
    except Exception as e:
        st.warning(f'Could not load scans from the API: {e}')
        recent = []

rows = normalize_recent(recent)
render_metrics(rows)

if not rows:
    st.info('No scans recorded yet. Run a scan from the console above.')
else:
    table = pd.DataFrame([{k: v for k, v in r.items() if not k.startswith('_')} for r in rows])
    st.dataframe(
        table,
        use_container_width=True,
        hide_index=True,
        column_config={'Risk': st.column_config.NumberColumn('Risk', format='%.2f')},
    )

    options = {f"{r['Time']} · {r['Type']} · {r['Indicator'][:40]}": i for i, r in enumerate(rows)}
    choice = st.selectbox('Open a scan for details', ['—'] + list(options.keys()))
    if choice != '—':
        selected = rows[options[choice]]
        if last and last.get('scan_id') == selected['_scan_id']:
            selected['_classification'] = last.get('classification')
            selected['_confidence'] = last.get('confidence')
            selected['_explanation'] = last.get('explanation')
        render_threat_details(selected)

with st.sidebar:
    st.divider()
    if st.button('Refresh graph summary'):
        try:
            st.session_state['graph_summary'] = api_get('/api/v1/graph/summary')
        except Exception as e:
            st.error(e)
    if st.session_state.get('graph_summary'):
        st.json(st.session_state['graph_summary'])
