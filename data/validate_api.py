"""Phase 9 API Validation Tests"""
import urllib.request, json, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

BASE = 'http://localhost:8000'

def req(method, path, body=None):
    url = BASE + path
    data = json.dumps(body).encode() if body else None
    headers = {'Content-Type': 'application/json'}
    r = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(r, timeout=15) as resp:
        return json.loads(resp.read())

print("=== Phase 9 API Validation ===\n")

# 1. Health check
h = req('GET', '/health')
print(f"[1] Health: status={h['status']} version={h['version']} engine={h['engine']} db={h['database']}")

# 2. Analyze
a = req('POST', '/analyze', {'goal_text': 'I want to crack UPSC in 6 months studying 3 hours a day'})
sid = a['session_id']
print(f"[2] Analyze: domain={a['domain']} confidence={a['confidence']:.2f} session_id={sid[:8]}...")

# 3. Score
s = req('POST', '/score', {
    'session_id': sid,
    'goal_text': 'I want to crack UPSC in 6 months studying 3 hours a day',
    'domain': a['domain']
})
bd = s.get('score_breakdown', [])
recs = s.get('recommendations', [])
print(f"[3] Score: reality_score={s['reality_score']} severity={s['severity']} factors={len(bd)} recs={len(recs)}")
for f in bd:
    print(f"     {f['factor']:<28} {f['deduction']:>+6.1f}  |  {f['reason'][:50]}")

# 4. Feedback
fb = req('POST', '/feedback', {
    'session_id': sid,
    'goal_text': 'I want to crack UPSC in 6 months',
    'domain': a['domain'],
    'score': s['reality_score'],
    'gaps': s['gaps'],
    'shap_values': s['shap_values'],
    'mode': 'brutal'
})
print(f"[4] Feedback: mode={fb['mode']} chars={len(fb['feedback_text'])}")

# 5. Plan
p = req('POST', '/plan', {
    'session_id': sid,
    'domain': a['domain'],
    'gaps': s['gaps'],
    'score': s['reality_score']
})
print(f"[5] Plan: milestones={len(p['milestones'])}")

# 6. Test a finance goal
a2 = req('POST', '/analyze', {'goal_text': 'I want to double my money in 3 months through FnO trading'})
s2 = req('POST', '/score', {
    'session_id': a2['session_id'],
    'goal_text': 'I want to double my money in 3 months through FnO trading',
    'domain': a2['domain']
})
print(f"[6] Finance goal: domain={a2['domain']} score={s2['reality_score']} severity={s2['severity']}")

# 7. Test startup
a3 = req('POST', '/analyze', {'goal_text': 'I will build a startup and become a unicorn in 1 year'})
s3 = req('POST', '/score', {
    'session_id': a3['session_id'],
    'goal_text': 'I will build a startup and become a unicorn in 1 year',
    'domain': a3['domain']
})
print(f"[7] Startup goal: domain={a3['domain']} score={s3['reality_score']} severity={s3['severity']}")

# 8. History
history = req('GET', '/history?limit=5')
print(f"[8] History: {len(history)} sessions returned")

print("\n=== ALL API TESTS PASSED ===")
