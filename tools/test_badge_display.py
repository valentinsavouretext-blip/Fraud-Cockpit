"""Test HTML rendering with certification badge."""

html_snippet = """
<html>
<head>
<style>
  .file-card{ background:#fff; border-radius:8px; padding:8px; box-shadow:0 1px 2px rgba(16,24,40,0.04); display:flex; flex-direction:column; position:relative; width: 220px; }
  .file-title{ font-weight:600; font-size:13px; margin-bottom:6px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap }
  .thumb{ width:100%; height:140px; display:flex; align-items:center; justify-content:center; background:#f3f6fb; border-radius:6px; overflow:hidden; position:relative }
  .thumb img{ max-width:100%; max-height:100% }
  .certified-badge{ position:absolute; top:4px; right:4px; background:#10b981; color:#fff; padding:4px 8px; border-radius:4px; font-size:11px; font-weight:600; display:flex; align-items:center; gap:4px; box-shadow:0 2px 4px rgba(0,0,0,0.2) }
  .certified-badge::before{ content:'✓'; font-size:12px; font-weight:bold }
</style>
</head>
<body>

<h2>Test: Certified Badge Display</h2>

<div style="display: grid; grid-template-columns: 1fr 1fr; gap: 20px;">
  <div>
    <h3>Without Certification</h3>
    <div class="file-card">
      <div class="file-title">PV.pdf</div>
      <div class="thumb" style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); justify-content: center; color: white;">
        <div style="text-align: center;">PDF<br><small>First Page</small></div>
      </div>
    </div>
  </div>
  
  <div>
    <h3>With Certification</h3>
    <div class="file-card">
      <div class="file-title">PV iPhone 16.pdf</div>
      <div class="thumb" style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); justify-content: center; color: white; position: relative;">
        <div style="text-align: center;">PDF<br><small>First Page</small></div>
        <div class="certified-badge" title="Government certified document">CERTIFIED</div>
      </div>
    </div>
  </div>
</div>

<p style="margin-top: 30px; color: #666; font-size: 14px;">
  <strong>Note:</strong> The badge appears in the top-right corner of certified PR documents.
  It shows when a PDF has a digital signature or government metadata.
</p>

</body>
</html>
"""

# Write to temp HTML file
with open('temp_badge_test.html', 'w') as f:
    f.write(html_snippet)

print("\n✓ Created temp_badge_test.html - Open in browser to see badge styling")
print("  The green badge with checkmark should appear in the top-right corner")
