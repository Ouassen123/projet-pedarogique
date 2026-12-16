import pdfplumber

with pdfplumber.open('/tmp/viewport_test.pdf') as p:
    page = p.pages[0]
    print(f'Page: {page.width*25.4/72:.2f}x{page.height*25.4/72:.2f}mm')
    for i, r in enumerate(page.rects[:10]):
        x0 = r['x0'] * 25.4 / 72
        y0 = r['top'] * 25.4 / 72
        x1 = r['x1'] * 25.4 / 72
        y1 = r['bottom'] * 25.4 / 72
        print(f'  R{i}: ({x0:.2f},{y0:.2f})->({x1:.2f},{y1:.2f}) = {x1-x0:.2f}x{y1-y0:.2f}mm')

# Now test WITH --viewport-size
import subprocess
subprocess.run([
    'wkhtmltopdf', '--page-width', '297mm', '--page-height', '210mm',
    '--orientation', 'landscape', '--dpi', '96',
    '--margin-top', '0', '--margin-bottom', '0', '--margin-left', '0', '--margin-right', '0',
    '--disable-local-file-access', '--quiet',
    '--viewport-size', '1122x794',
    '/tmp/test_vp.html', '/tmp/viewport_test2.pdf'
], capture_output=True)

with pdfplumber.open('/tmp/viewport_test2.pdf') as p:
    page = p.pages[0]
    print(f'\nWITH --viewport-size 1122x794:')
    print(f'Page: {page.width*25.4/72:.2f}x{page.height*25.4/72:.2f}mm')
    for i, r in enumerate(page.rects[:10]):
        x0 = r['x0'] * 25.4 / 72
        y0 = r['top'] * 25.4 / 72
        x1 = r['x1'] * 25.4 / 72
        y1 = r['bottom'] * 25.4 / 72
        print(f'  R{i}: ({x0:.2f},{y0:.2f})->({x1:.2f},{y1:.2f}) = {x1-x0:.2f}x{y1-y0:.2f}mm')
