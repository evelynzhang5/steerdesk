Read the repository's instructions and evaluation code. Build a standalone CPU-only
results audit under steering/steerdesk_controls/. Check required columns, duplicate
method/seed/strength combinations, missing controls and paired seed coverage.
Use existing result schemas where possible; document the mapping. Add synthetic
fixtures clearly labeled as such and tests for malformed inputs. Do not invent
measured results or change the steering method. Do not launch GPU jobs, download
weights, push commits or merge branches. Save the audit summary and handoff under
STEERDESK_OUTPUT_DIR.
