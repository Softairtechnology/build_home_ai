import math
import google.generativeai as genai
import xml.etree.ElementTree as ET

def export_drawio(rooms, plot_w, plot_d, filename="floorplan.drawio"):

    mxfile = ET.Element('mxfile', host="app.diagrams.net")
    diagram = ET.SubElement(mxfile, 'diagram', name="Floor Plan", id="floorplan")
    mxGraphModel = ET.SubElement(diagram, 'mxGraphModel', dx="0", dy="0", grid="1", gridSize="10", guides="1")
    root_elem = ET.SubElement(mxGraphModel, 'root')

    ET.SubElement(root_elem, 'mxCell', id="0")
    ET.SubElement(root_elem, 'mxCell', id="1", parent="0") 

    plot_cell = ET.SubElement(
        root_elem, 'mxCell', id="plot", parent="0",
        style="rounded=0;strokeColor=black;fillColor=none;", vertex="1"
    )
    ET.SubElement(plot_cell, 'mxGeometry', attrib={
        'x': "0", 'y': "0", 'width': str(plot_w), 'height': str(plot_d), 'as': "geometry"
    })

    for idx, r in enumerate(rooms):
        room_cell = ET.SubElement(
            root_elem, 'mxCell',
            id=f"room{idx}", value=r['name'],
            style="rounded=0;strokeColor=black;fillColor=none;", vertex="1", parent="plot"
        )
        x = r['cx'] - r['w']/2
        y = r['cy'] - r['l']/2
        ET.SubElement(room_cell, 'mxGeometry', attrib={
            'x': str(x), 'y': str(y),
            'width': str(r['w']), 'height': str(r['l']), 'as': "geometry"
        })

    tree = ET.ElementTree(mxfile)
    tree.write(filename, encoding="utf-8", xml_declaration=True)
    print(f"\nFloor plan exported as '{filename}'. Open in diagrams.net to view.")


genai.configure(api_key="AIzaSyBuGHa-b1mOZne_XtU9ShGdrxhEfy3kd84") 
model = genai.GenerativeModel("gemini-2.0-flash")

HEADER = '\033[95m\033[1m'
BOLD = '\033[1m'
CYAN = '\033[96m'
END = '\033[0m'

def calculate_dimensions(area, ratio=1.2, min_w=5, min_l=5, max_w=20, max_l=25):
    w = math.sqrt(area / ratio)
    l = w * ratio
    w = max(min_w, min(w, max_w))
    l = max(min_l, min(l, max_l))
    return round(w, 1), round(l, 1)

def generate_layout_engine(plot_w, plot_d, bhk, extra_toilets, garden=False, pooja=False, parking=False):
    BASE_UNIT_AREA = 25
    COVERAGE_RATIO = 0.6
    plot_area = plot_w * plot_d
    target_built_up = plot_area * COVERAGE_RATIO

    MIN_ROOM_AREA = {
        "LIVING": 120,
        "MASTER BED": 100,
        "BEDROOM": 90,
        "KITCHEN": 50,
        "BATH/WC": 30,
        "POOJA ROOM": 25,
        "TOILET": 30,
        "GARDEN": 50,
        "PARKING": 100
    }

    base_structure = [
        {"name": "LIVING", "u": 6, "cx": 0.5, "cy": 0.5,
         "logic": "Central social space, largest public area"},
        {"name": "KITCHEN", "u": 3, "cx": 0.82, "cy": 0.18,
         "logic": "Compact but functional cooking zone"},
        {"name": "MASTER BED", "u": 5, "cx": 0.18, "cy": 0.18,
         "logic": "Primary private sleeping space"},
        {"name": "BATH/WC", "u": 2, "cx": 0.12, "cy": 0.55,
         "logic": "Utility space with wet core efficiency"},
    ]

    if pooja:
        base_structure.append({
            "name": "POOJA ROOM", "u": 1, "cx": 0.82, "cy": 0.82,
            "logic": "Sacred niche, minimal footprint"
        })
    if garden:
        base_structure.append({
            "name": "GARDEN", "u": 6, "cx": 0.5, "cy": 0.9,
            "logic": "Open garden area, optional"
        })
    if parking:
        base_structure.append({
            "name": "PARKING", "u": 8, "cx": 0.9, "cy": 0.1,
            "logic": "Parking area, optional"
        })

    for i in range(2, bhk + 1):
        base_structure.append({
            "name": f"BEDROOM-{i}", "u": 4,
            "cx": 0.18 + (i - 1) * 0.35, "cy": 0.82,
            "logic": "North/East for morning sunlight"
        })

    for i in range(extra_toilets):
        base_structure.append({
            "name": f"TOILET-{i+1}", "u": 2,
            "cx": 0.45 + i * 0.1, "cy": 0.18,
            "logic": "Extra toilet placement if requested"
        })

    total_required_area = 0
    for r in base_structure:
        area = r["u"] * BASE_UNIT_AREA
        for key, min_area in MIN_ROOM_AREA.items():
            if r["name"].startswith(key):
                area = max(area, min_area)
        total_required_area += area

    if total_required_area > target_built_up:
        raise ValueError(
            f"Plot too small: Required {total_required_area} sq.ft, "
            f"Available {int(target_built_up)} sq.ft"
        )

    rooms = []
    for r in base_structure:
        area = r["u"] * BASE_UNIT_AREA
        for key, min_area in MIN_ROOM_AREA.items():
            if r["name"].startswith(key):
                area = max(area, min_area)
        rw, rl = calculate_dimensions(area)
        rooms.append({
            "name": r["name"],
            "area": area,
            "w": rw,
            "l": rl,
            "cx": round(plot_w * r["cx"], 1),
            "cy": round(plot_d * r["cy"], 1),
            "logic": r["logic"]
        })
    return rooms

def draw_coordinate_map_clean(rooms, plot_w, plot_d):
    width_chars = 50
    height_chars = 25
    grid = [[" " for _ in range(width_chars)] for _ in range(height_chars)]
    scale_x = plot_w / (width_chars - 2)
    scale_y = plot_d / (height_chars - 2)

    for x in range(width_chars):
        grid[0][x] = "-"
        grid[height_chars - 1][x] = "-"
    for y in range(height_chars):
        grid[y][0] = "|"
        grid[y][width_chars - 1] = "|"
    grid[0][0] = "+"
    grid[0][width_chars - 1] = "+"
    grid[height_chars - 1][0] = "+"
    grid[height_chars - 1][width_chars - 1] = "+"

    for r in rooms:
        w = max(3, int(r['w'] / scale_x))
        l = max(2, int(r['l'] / scale_y))
        cx = int(r['cx'] / scale_x)
        cy = int(r['cy'] / scale_y)

        x1 = max(1, cx - w // 2)
        y1 = max(1, cy - l // 2)
        x2 = min(width_chars - 2, x1 + w)
        y2 = min(height_chars - 2, y1 + l)

        grid[y1][x1] = "+"
        grid[y1][x2] = "+"
        grid[y2][x1] = "+"
        grid[y2][x2] = "+"
        for x in range(x1 + 1, x2):
            grid[y1][x] = "-"
            grid[y2][x] = "-"
        for y in range(y1 + 1, y2):
            grid[y][x1] = "|"
            grid[y][x2] = "|"

        label = r['name'][:x2 - x1 - 1]
        if label:
            lx = x1 + 1
            ly = y1 + (y2 - y1) // 2
            for i, ch in enumerate(label):
                if lx + i < x2:
                    grid[ly][lx + i] = ch

    print("\nMAP 1: CLEAN COORDINATE-BASED FLOOR PLAN")
    for row in grid:
        print("".join(row))

def main():
    print(f"\n{HEADER}=================================================={END}")
    print(f"{HEADER}        RESIDENTIAL ARCHITECTURAL ENGINE        {END}")
    print(f"{HEADER}=================================================={END}")

    while True:
        try:
            L = float(input(f"{BOLD}Enter Plot Length (ft): {END}"))
            D = float(input(f"{BOLD}Enter Plot Depth (ft):  {END}"))
            B = int(input(f"{BOLD}Number of BHK:          {END}"))
            G = input(f"{BOLD}Add Garden? (y/n):      {END}").lower() == 'y'
            P = input(f"{BOLD}Add Pooja Room? (y/n):   {END}").lower() == 'y'
            PK = input(f"{BOLD}Add Parking? (y/n):      {END}").lower() == 'y'
            T = int(input(f"{BOLD}Extra Toilets:          {END}"))

            rooms = generate_layout_engine(L, D, B, T, garden=G, pooja=P, parking=PK)

            print(f"\n{CYAN}PROJECT SPECIFICATIONS & ARCHITECTURAL LOGIC:{END}")
            print("+" + "-" * 15 + "+" + "-" * 10 + "+" + "-" * 10 + "+" + "-" * 15 + "+" + "-" * 35 + "+")
            print(f"| {'Room':<13} | {'Width':<8} | {'Length':<8} | {'Coord':<13} | {'Placement Logic':<33} |")
            print("+" + "-" * 15 + "+" + "-" * 10 + "+" + "-" * 10 + "+" + "-" * 15 + "+" + "-" * 35 + "+")
            for r in rooms:
                c = f"({r['cx']}, {r['cy']})"
                print("+" + "-" * 15 + "+" + "-" * 10 + "+" + "-" * 10 + "+" + "-" * 15 + "+" + "-" * 35 + "+")
            for r in rooms:
                c = f"({r['cx']}, {r['cy']})"
                print(f"| {r['name']:<13} | {r['w']:<8} | {r['l']:<8} | {c:<13} | {r['logic']:<33} |")
            print("+" + "-" * 15 + "+" + "-" * 10 + "+" + "-" * 10 + "+" + "-" * 15 + "+" + "-" * 35 + "+")

            draw_coordinate_map_clean(rooms, L, D)
            export_drawio(rooms, L, D)


            room_details = ", ".join(
                f"{r['name']} ({r['w']}x{r['l']}) at {r['cx']},{r['cy']}"
                for r in rooms
            )
            print(f"\nMAP 2: AI ARCHITECTURAL INTERPRETATION")
            try:
                prompt = (
                    f"Draw a clear ASCII floor plan for a {L}x{D} ft plot. "
                    f"Rooms: {room_details}. "
                    f"Use # for walls. Show doors. Return ASCII only."
                )
                response = model.generate_content(prompt)
                print(response.text)
            except Exception:
                print("API limit reached. ASCII map above shown as primary reference.")

            if input(f"\n{BOLD}Generate another variation? (y/n): {END}").lower() != 'y':
                break

        except Exception as e:
            print(f"System Error: {e}")

if __name__ == "__main__":
    main()
                