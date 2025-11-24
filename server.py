from flask import Flask, request, jsonify
from flask_cors import CORS
import win32print
import win32ui
import win32con
from waitress import serve

app = Flask(__name__)
CORS(app)  # Enable CORS for all routes

# Get Default Printer Name
printer_name = win32print.GetDefaultPrinter()
print(f"🖨️ Default Printer: {printer_name}")

def wrap_text(pdc, text, max_width, prefix=""):
    clean_text = text.replace('\n', ' ').replace('\r', ' ').strip()
    
    if not clean_text:
        return []
    
    CONTENT_CHARS_PER_LINE = 23
    
    lines = []
    
    # split the content into 23 characters 
    for i in range(0, len(clean_text), CONTENT_CHARS_PER_LINE):
        chunk = clean_text[i:i + CONTENT_CHARS_PER_LINE]
        lines.append(chunk)
    
    return lines

@app.route('/print', methods=['POST'])
def print_ticket():
    try:
        data = request.json
        ticket_number = data.get("ticketNumber", "0000")
        company_name = data.get("companyName", "Unknown Organization")
        service_name = data.get("serviceName", "Unknown ")
        created_at = data.get("createdAt", "Unknown Time")

        print(ticket_number, company_name, service_name, created_at)

        # Open printer
        hprinter = win32print.OpenPrinter(printer_name)
        pdc = win32ui.CreateDC()
        pdc.CreatePrinterDC(printer_name)

        pdc.SetMapMode(win32con.MM_TWIPS)  # Scale to printer DPI
        pdc.StartDoc("Ticket Print")
        pdc.StartPage()

        font_regular = win32ui.CreateFont({
            "name": "Arial",
            "height": 250,  # Font size (twips, 1/1440 inch)
            "weight": 600,  # Bold text
        })
        pdc.SelectObject(font_regular)

        # ✅ Adjust Printing Coordinates (Ensure everything fits)
        x = 100  # X position (left margin)
        y = 100  # Y position (start from top)

        line_height = -350  # Adjust spacing (negative moves down)
        max_width = 4000
        
        pdc.TextOut(x, y, "==============================")
        y += line_height
        pdc.TextOut(x, y, "                        MESOB Ticket           ")
        y += line_height
        pdc.TextOut(x, y, f"Ticket: {ticket_number}")
        y += line_height

        font_large = win32ui.CreateFont({
            "name": "Arial",
            "height": 400,  # Larger font size (twips)
            "weight": 600,  # Bold text
        })
        pdc.SelectObject(font_large)
        pdc.TextOut(x, y, f"Number: {ticket_number.split('-')[-1]}")
        y += line_height

        pdc.SelectObject(font_regular)

        # Organization
        org_lines = wrap_text(pdc, company_name, max_width, "Organization: ")
        
        if org_lines:
            pdc.TextOut(x, y, "Organization: ")
            prefix_width = pdc.GetTextExtent("Organization: ")[0]
            pdc.TextOut(x + prefix_width, y, org_lines[0])
            y += line_height
            
            for line in org_lines[1:]:
                pdc.TextOut(x + prefix_width, y, line)
                y += line_height
        else:
            pdc.TextOut(x, y, "Organization: ")
            y += line_height

        # Service
        service_lines = wrap_text(pdc, service_name, max_width, "Service Name: ")
        
        if service_lines:
            pdc.TextOut(x, y, "Service Name: ")
            prefix_width = pdc.GetTextExtent("Service Name: ")[0]
            pdc.TextOut(x + prefix_width, y, service_lines[0])
            y += line_height
            
            for line in service_lines[1:]:
                pdc.TextOut(x + prefix_width, y, line)
                y += line_height
        else:
            pdc.TextOut(x, y, "Service Name: ")
            y += line_height

        pdc.TextOut(x, y, f"Printed at: {created_at}")
        y += line_height
        pdc.TextOut(x, y, "==============================")

        pdc.EndPage()
        pdc.EndDoc()
        pdc.DeleteDC()
        win32print.ClosePrinter(hprinter)

        return jsonify({"message": "✅ Printed Successfully!"}), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    serve(app, host='0.0.0.0', port=3033, threads=4)