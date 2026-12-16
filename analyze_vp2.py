import pdfplumber, subprocess

# Test 1: WITHOUT --disable-smart-shrinking (current behavior)
subprocess.run([
    'wkhtmltopdf', '--page-width', '297mm', '--page-height', '210mm',
    '--orientation', 'landscape', '--dpi', '96',
    '--margin-top', '0', '--margin-bottom', '0', '--margin-left', '0', '--margin-right', '0',
    '--disable-local-file-access', '--quiet',
    '/tmp/test_vp.html', '/tmp/test_nosmart.pdf'
], capture_output=True)

with pdfplumber.open('/tmp/test_nosmart.pdf') as p:
    page = p.pages[0]
    print(f'WITHOUT --disable-smart-shrinking:')
    print(f'  Page: {page.width*25.4/72:.2f}x{page.height*25.4/72:.2f}mm')
    for i, r in enumerate(page.rects[:6]):
        x0 = r['x0'] * 25.4 / 72; y0 = r['top'] * 25.4 / 72
        x1 = r['x1'] * 25.4 / 72; y1 = r['bottom'] * 25.4 / 72
        print(f'  R{i}: ({x0:.2f},{y0:.2f})->({x1:.2f},{y1:.2f}) = {x1-x0:.2f}x{y1-y0:.2f}mm')

# Test 2: WITH --disable-smart-shrinking
subprocess.run([
    'wkhtmltopdf', '--page-width', '297mm', '--page-height', '210mm',
    '--orientation', 'landscape', '--dpi', '96',
    '--margin-top', '0', '--margin-bottom', '0', '--margin-left', '0', '--margin-right', '0',
    '--disable-local-file-access', '--quiet',
    '--disable-smart-shrinking',
    '/tmp/test_vp.html', '/tmp/test_smart.pdf'
], capture_output=True)

with pdfplumber.open('/tmp/test_smart.pdf') as p:
    page = p.pages[0]
    print(f'\nWITH --disable-smart-shrinking:')
    print(f'  Page: {page.width*25.4/72:.2f}x{page.height*25.4/72:.2f}mm')
    for i, r in enumerate(page.rects[:6]):
        x0 = r['x0'] * 25.4 / 72; y0 = r['top'] * 25.4 / 72
        x1 = r['x1'] * 25.4 / 72; y1 = r['bottom'] * 25.4 / 72
        print(f'  R{i}: ({x0:.2f},{y0:.2f})->({x1:.2f},{y1:.2f}) = {x1-x0:.2f}x{y1-y0:.2f}mm')

# Test 3: WITH --disable-smart-shrinking AND --viewport-size
subprocess.run([
    'wkhtmltopdf', '--page-width', '297mm', '--page-height', '210mm',
    '--orientation', 'landscape', '--dpi', '96',
    '--margin-top', '0', '--margin-bottom', '0', '--margin-left', '0', '--margin-right', '0',
    '--disable-local-file-access', '--quiet',
    '--disable-smart-shrinking',
    '--viewport-size', '1122x794',
    '/tmp/test_vp.html', '/tmp/test_smart_vp.pdf'
], capture_output=True)

with pdfplumber.open('/tmp/test_smart_vp.pdf') as p:
    page = p.pages[0]
    print(f'\nWITH --disable-smart-shrinking AND --viewport-size 1122x794:')
    print(f'  Page: {page.width*25.4/72:.2f}x{page.height*25.4/72:.2f}mm')
    for i, r in enumerate(page.rects[:6]):
        x0 = r['x0'] * 25.4 / 72; y0 = r['top'] * 25.4 / 72
        x1 = r['x1'] * 25.4 / 72; y1 = r['bottom'] * 25.4 / 72
        print(f'  R{i}: ({x0:.2f},{y0:.2f})->({x1:.2f},{y1:.2f}) = {x1-x0:.2f}x{y1-y0:.2f}mm')
