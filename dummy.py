from pathlib import Path

file = Path(r"D:\SVCE-law\SVCE-law\SVCE-law\app\services\strategy_engine.py")
text = file.read_text(encoding="utf-8")

old = "print(f\"   Timeline: {f'✅ {collected['timeline']}' if collected['timeline'] else '❌'}\")"
new = "print(f\"   Timeline: {f'✅ {collected[\\\"timeline\\\"]}' if collected['timeline'] else '❌'}\")"

if old not in text:
    print("❌ Target line not found. File content may be different.")
else:
    file.write_text(text.replace(old, new), encoding="utf-8")
    print("✅ Timeline f-string syntax error fixed successfully.")
