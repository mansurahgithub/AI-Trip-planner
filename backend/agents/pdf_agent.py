"""PDF Generator Agent  ReportLab-based professional travel report."""
from pathlib import Path
from typing import Any, Dict, List
from datetime import datetime

from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    HRFlowable, PageBreak, KeepTogether
)

from state import TripState

PDF_DIR = Path("./generated_pdfs")
PDF_DIR.mkdir(exist_ok=True)

#  Brand palette 
C_DARK   = colors.HexColor("#0f172a")
C_BLUE   = colors.HexColor("#3b82f6")
C_TEAL   = colors.HexColor("#0ea5e9")
C_GREEN  = colors.HexColor("#10b981")
C_AMBER  = colors.HexColor("#f59e0b")
C_RED    = colors.HexColor("#ef4444")
C_LIGHT  = colors.HexColor("#f8fafc")
C_GRAY   = colors.HexColor("#64748b")
C_BORDER = colors.HexColor("#e2e8f0")
WHITE    = colors.white


#  Entry point 

def generate_pdf(state: TripState) -> TripState:
    session_id = state.get("session_id", "unknown")
    pdf_path = PDF_DIR / f"trip_plan_{session_id}.pdf"

    try:
        doc = SimpleDocTemplate(
            str(pdf_path), pagesize=A4,
            rightMargin=2 * cm, leftMargin=2 * cm,
            topMargin=2 * cm, bottomMargin=2 * cm,
        )
        styles = _styles()
        story: List = []

        # Cover on its own page
        story.extend(_cover(state, styles))
        story.append(PageBreak())

        # Summary + Transport + Hotel + Weather all flow together (no PageBreaks between)
        story.extend(_summary(state, styles))
        story.extend(_sec_transport(state, styles))
        story.extend(_sec_hotel(state, styles))
        story.extend(_sec_weather(state, styles))
        story.append(PageBreak())

        # Itinerary gets its own page(s)
        story.extend(_sec_itinerary(state, styles))
        story.append(PageBreak())

        # Budget + Places + Packing + Emergency flow together
        story.extend(_sec_budget(state, styles))
        story.extend(_sec_places(state, styles))
        story.extend(_sec_packing(state, styles))
        story.extend(_sec_emergency(state, styles))

        doc.build(story)

        pdf_status = {"generated": True, "path": str(pdf_path), "filename": pdf_path.name}
        statuses = dict(state.get("agent_statuses", {}))
        statuses["pdf_generator"] = "completed"
        messages = list(state.get("messages", []))
        messages.append(f" PDF Generator: Report created  {pdf_path.name}")
        return {**state, "pdf_status": pdf_status, "pdf_path": str(pdf_path),
                "agent_statuses": statuses, "messages": messages}

    except Exception as e:
        import traceback; traceback.print_exc()
        statuses = dict(state.get("agent_statuses", {}))
        statuses["pdf_generator"] = "failed"
        errors = dict(state.get("errors", {}))
        errors["pdf_generator"] = str(e)
        return {**state, "agent_statuses": statuses, "errors": errors}


#  Style factory 

def _styles() -> Dict[str, ParagraphStyle]:
    return {
        "h_cover":   ParagraphStyle("hc",  fontSize=30, textColor=WHITE, alignment=TA_CENTER, fontName="Helvetica-Bold", spaceAfter=6),
        "sub_cover": ParagraphStyle("sc",  fontSize=13, textColor=colors.HexColor("#bfdbfe"), alignment=TA_CENTER, fontName="Helvetica"),
        "section":   ParagraphStyle("sec", fontSize=13, textColor=C_DARK, fontName="Helvetica-Bold", spaceBefore=6, spaceAfter=4),
        "day_hdr":   ParagraphStyle("dh",  fontSize=11, textColor=C_BLUE, fontName="Helvetica-Bold", spaceBefore=6, spaceAfter=3),
        "body":      ParagraphStyle("b",   fontSize=9,  textColor=C_DARK, fontName="Helvetica", spaceAfter=2, leading=13),
        "small":     ParagraphStyle("sm",  fontSize=8,  textColor=C_GRAY, fontName="Helvetica", spaceAfter=2, leading=11),
        "tip":       ParagraphStyle("tip", fontSize=8,  textColor=colors.HexColor("#065f46"), fontName="Helvetica-Oblique", leftIndent=8),
        "hl":        ParagraphStyle("hl",  fontSize=10, textColor=C_BLUE, fontName="Helvetica-Bold", spaceAfter=3),
        "footer":    ParagraphStyle("ft",  fontSize=8,  textColor=C_GRAY, alignment=TA_CENTER, fontName="Helvetica"),
        # Cell styles for summary table  wrap-safe
        "cell_label": ParagraphStyle("cl", fontSize=8,  textColor=C_GRAY, fontName="Helvetica-Bold", leading=11),
        "cell_value": ParagraphStyle("cv", fontSize=9,  textColor=C_DARK, fontName="Helvetica", leading=12),
    }


def _tbl(header_color) -> TableStyle:
    return TableStyle([
        ("BACKGROUND",    (0, 0), (-1, 0), header_color),
        ("TEXTCOLOR",     (0, 0), (-1, 0), WHITE),
        ("FONTNAME",      (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE",      (0, 0), (-1, 0), 9),
        ("FONTNAME",      (0, 1), (-1, -1), "Helvetica"),
        ("FONTSIZE",      (0, 1), (-1, -1), 9),
        ("TEXTCOLOR",     (0, 1), (-1, -1), C_DARK),
        ("ROWBACKGROUNDS",(0, 1), (-1, -1), [WHITE, C_LIGHT]),
        ("GRID",          (0, 0), (-1, -1), 0.5, C_BORDER),
        ("TOPPADDING",    (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING",   (0, 0), (-1, -1), 7),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 7),
        ("ALIGN",         (0, 0), (-1, -1), "LEFT"),
        ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
    ])

def _hr(color=C_BLUE) -> HRFlowable:
    return HRFlowable(width="100%", thickness=1.5, color=color, spaceAfter=5, spaceBefore=2)

def _sp(h=0.2) -> Spacer:
    return Spacer(1, h * cm)


#  Sections 

def _cover(state: TripState, st: Dict) -> list:
    prefs   = state.get("trip_preferences", {})
    profile = state.get("user_profile", {})
    review  = state.get("review_status", {})

    dest    = prefs.get("destination", "Your Destination").upper()
    source  = prefs.get("source", "")
    start   = prefs.get("start_date", "")
    end     = prefs.get("end_date", "")
    days    = prefs.get("trip_duration_days", 5)
    n       = profile.get("num_travelers", 2)
    ttype   = profile.get("travel_type", "couple").title()
    budget  = prefs.get("budget", 0)
    cur     = prefs.get("currency", "INR")
    score   = review.get("quality_score", 90)

    cover_data = [
        [Paragraph("  AI TRIP PLANNER", ParagraphStyle("brand", fontSize=11,
            textColor=colors.HexColor("#93c5fd"), alignment=TA_CENTER, fontName="Helvetica"))],
        [Paragraph(dest, st["h_cover"])],
        [Paragraph("Complete Travel Guide & Itinerary", st["sub_cover"])],
        [Spacer(1, 0.3 * cm)],
        [Paragraph(f"{source}    {dest}", ParagraphStyle("route", fontSize=12,
            textColor=WHITE, alignment=TA_CENTER, fontName="Helvetica"))],
        [Paragraph(f"{start}  to  {end}    {days} Days    {n} Travelers ({ttype})",
            ParagraphStyle("meta", fontSize=10, textColor=colors.HexColor("#bfdbfe"),
                           alignment=TA_CENTER, fontName="Helvetica"))],
        [Spacer(1, 0.4 * cm)],
        [Paragraph(f"Budget: {cur} {budget:,}  |  Plan Quality: {score}/100",
            ParagraphStyle("bud", fontSize=11, textColor=C_AMBER,
                           alignment=TA_CENTER, fontName="Helvetica-Bold"))],
        [Spacer(1, 0.3 * cm)],
        [Paragraph(f"Generated {datetime.now().strftime('%B %d, %Y at %I:%M %p')}",
            ParagraphStyle("gen", fontSize=9, textColor=colors.HexColor("#94a3b8"),
                           alignment=TA_CENTER, fontName="Helvetica"))],
    ]
    tbl = Table([[row[0]] for row in cover_data], colWidths=[17 * cm])
    tbl.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, -1), C_DARK),
        ("TOPPADDING",    (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("LEFTPADDING",   (0, 0), (-1, -1), 20),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 20),
    ]))
    return [Spacer(1, 2 * cm), tbl, _sp(1)]


def _summary(state: TripState, st: Dict) -> list:
    prefs   = state.get("trip_preferences", {})
    profile = state.get("user_profile", {})
    budget  = state.get("budget_summary", {})
    weather = state.get("weather_data", {})
    itin    = state.get("itinerary", {})
    cur     = prefs.get("currency", "INR")

    elems = [Paragraph("  TRIP SUMMARY", st["section"]), _hr()]

    #  Use Paragraph objects in cells so long text wraps cleanly 
    def lbl(text): return Paragraph(text, st["cell_label"])
    def val(text): return Paragraph(str(text), st["cell_value"])

    # Truncate safely
    climate = weather.get("general_climate", "")
    climate = climate[:55] + "" if len(climate) > 55 else climate
    food    = prefs.get("food_preference", "")
    food    = food[:35] + "" if len(food) > 35 else food

    # Two-column key/value layout: [label, value, label, value]
    # Each pair gets equal column width so nothing overflows
    COL_W = [3.2*cm, 5.1*cm, 3.2*cm, 5.5*cm]   # total  17 cm
    rows = [
        [lbl(" Destination"), val(prefs.get("destination", "")),
         lbl(" Travelers"),   val(profile.get("num_travelers", 2))],

        [lbl(" From"),        val(prefs.get("source", "")),
         lbl(" Travel Type"), val(profile.get("travel_type", "").title())],

        [lbl(" Start Date"),  val(prefs.get("start_date", "")),
         lbl(" End Date"),    val(prefs.get("end_date", ""))],

        [lbl(" Duration"),    val(f"{prefs.get('trip_duration_days', 5)} days"),
         lbl(" Budget"),      val(f"{cur} {prefs.get('budget', 0):,}")],

        [lbl(" Weather"),    val(climate),
         lbl(" Hotel Pref"),  val(prefs.get("hotel_preference", "").title())],

        [lbl(" Food"),        val(food),
         lbl(" Per Day"),     val(f"{cur} {budget.get('per_day', 0):,}")],
    ]

    t = Table(rows, colWidths=COL_W)
    t.setStyle(TableStyle([
        ("FONTNAME",      (0, 0), (-1, -1), "Helvetica"),
        ("FONTSIZE",      (0, 0), (-1, -1), 9),
        ("VALIGN",        (0, 0), (-1, -1), "TOP"),
        ("ROWBACKGROUNDS",(0, 0), (-1, -1), [WHITE, C_LIGHT]),
        ("GRID",          (0, 0), (-1, -1), 0.5, C_BORDER),
        ("TOPPADDING",    (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING",   (0, 0), (-1, -1), 7),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 7),
    ]))
    elems.append(t)

    highlights = itin.get("highlights", [])
    if highlights:
        elems += [_sp(0.2), Paragraph(" Trip Highlights", st["hl"])]
        for h in highlights:
            elems.append(Paragraph(f" {h}", st["body"]))
    return elems


def _sec_transport(state: TripState, st: Dict) -> list:
    t_data  = state.get("transport_data", {})
    prefs   = state.get("trip_preferences", {})
    cur     = prefs.get("currency", "INR")
    options = t_data.get("outbound", {}).get("options", [])

    elems = [_sp(0.3), Paragraph("  FLIGHTS & TRANSPORT", st["section"]), _hr(C_TEAL)]

    if options:
        hdr = [["Airline", "Route", "Duration", f"Total ({cur})", f"Per Person ({cur})"]]
        rows = [[
            Paragraph(o.get("airline", ""), ParagraphStyle("tc", fontSize=9, fontName="Helvetica")),
            Paragraph(o.get("route", "")[:30], ParagraphStyle("tc2", fontSize=9, fontName="Helvetica")),
            o.get("duration", ""),
            f"{o.get('total_price', 0):,}",
            f"{o.get('estimated_price_per_person', 0):,}",
        ] for o in options[:4]]
        tbl = Table(hdr + rows, colWidths=[3.2*cm, 5*cm, 2.4*cm, 3.2*cm, 3.2*cm])
        tbl.setStyle(_tbl(C_TEAL))
        elems += [Paragraph("Outbound Flights", st["hl"]), tbl]

    local = t_data.get("local_transport", {})
    if local:
        elems.append(_sp(0.15))
        elems.append(Paragraph(
            f" Local Transport: {local.get('recommended','')}  (~{cur} {local.get('average_daily_cost',0)}/day)",
            st["body"]))
    return elems


def _sec_hotel(state: TripState, st: Dict) -> list:
    h_data  = state.get("hotel_data", {})
    prefs   = state.get("trip_preferences", {})
    cur     = prefs.get("currency", "INR")
    options = h_data.get("options", [])

    elems = [_sp(0.3), Paragraph("  HOTEL RECOMMENDATIONS", st["section"]), _hr(C_GREEN)]
    if options:
        hdr = [["Hotel Name", "Rating", f"Per Night ({cur})", "Amenities"]]
        rows = [[
            Paragraph(h.get("name", "")[:35], ParagraphStyle("hn", fontSize=9, fontName="Helvetica")),
            f" {h.get('rating', 0)}",
            f"{h.get('price_per_night', 0):,}",
            Paragraph(", ".join(h.get("amenities", [])[:3]), ParagraphStyle("am", fontSize=9, fontName="Helvetica")),
        ] for h in options[:4]]
        tbl = Table(hdr + rows, colWidths=[5.5*cm, 2.5*cm, 3*cm, 6*cm])
        tbl.setStyle(_tbl(C_GREEN))
        elems.append(tbl)
    return elems


def _sec_weather(state: TripState, st: Dict) -> list:
    w         = state.get("weather_data", {})
    forecasts = w.get("forecasts", [])

    elems = [_sp(0.3), Paragraph("  WEATHER FORECAST", st["section"]), _hr(C_AMBER)]
    elems.append(Paragraph(f"Climate overview: {w.get('general_climate', 'N/A')}", st["body"]))

    if forecasts:
        hdr = [["Date", "Min C", "Max C", "Condition", "Humidity"]]
        rows = [[
            f.get("date", ""),
            f"{f.get('temp_min',0):.0f}",
            f"{f.get('temp_max',0):.0f}",
            f.get("description", "").title(),
            f"{f.get('humidity',0)}%",
        ] for f in forecasts[:5]]
        tbl = Table(hdr + rows, colWidths=[3.8*cm, 2.5*cm, 2.5*cm, 5.4*cm, 2.8*cm])
        tbl.setStyle(_tbl(C_AMBER))
        elems.append(tbl)

    packing = w.get("packing_suggestions", [])
    if packing:
        elems += [_sp(0.15),
                  Paragraph("Weather packing: " + "    ".join(packing[:5]), st["small"])]
    return elems


def _sec_itinerary(state: TripState, st: Dict) -> list:
    itin  = state.get("itinerary", {})
    days  = itin.get("days", [])
    prefs = state.get("trip_preferences", {})
    cur   = prefs.get("currency", "INR")

    elems = [Paragraph("  DAY-BY-DAY ITINERARY", st["section"]), _hr()]

    for day_plan in days:
        day_num = day_plan.get("day", 1)
        title   = day_plan.get("title", f"Day {day_num}")
        d_bud   = day_plan.get("daily_budget", 0)

        block = [
            Paragraph(f"Day {day_num}: {title}  |  Budget: {cur} {d_bud:,}", st["day_hdr"]),
        ]

        for period, emoji in [("morning", ""), ("afternoon", ""), ("evening", "")]:
            slot = day_plan.get(period, {})
            if not slot:
                continue
            block.append(Paragraph(
                f"{emoji}  {slot.get('time','')}  <b>{slot.get('activity','')}</b>  ({slot.get('duration','')})",
                st["body"]))
            block.append(Paragraph(slot.get("description", ""), st["small"]))
            if slot.get("tips"):
                block.append(Paragraph(f" {slot['tips']}", st["tip"]))
            cost = slot.get("cost_estimate", 0)
            block.append(Paragraph(f"Est. cost: {cur} {cost:,}", st["small"]))

        meals = day_plan.get("meals", {})
        if meals:
            meal_str = (
                f" B: {meals.get('breakfast','')}   "
                f" L: {meals.get('lunch','')}   "
                f" D: {meals.get('dinner','')}"
            )
            block.append(Paragraph(meal_str, st["small"]))

        block.append(HRFlowable(width="100%", thickness=0.5, color=C_BORDER, spaceAfter=3))
        elems.append(KeepTogether(block))

    return elems


def _sec_budget(state: TripState, st: Dict) -> list:
    b   = state.get("budget_summary", {})
    bkd = b.get("breakdown", {})
    cur = b.get("currency", "INR")

    elems = [Paragraph("  BUDGET BREAKDOWN", st["section"]), _hr(C_GREEN)]

    # 4-cell summary stat row
    def stat_para(label, value, bg):
        return Paragraph(
            f"<b>{label}</b><br/>{value}",
            ParagraphStyle("sp", fontSize=9, fontName="Helvetica-Bold",
                           alignment=TA_CENTER, textColor=WHITE, leading=14))

    stat_row = [[
        stat_para("Total Budget",    f"{cur} {b.get('total_budget',0):,}",  C_DARK),
        stat_para("Estimated Cost",  f"{cur} {b.get('total_estimated',0):,}", C_BLUE),
        stat_para("Savings",         f"{cur} {max(b.get('savings',0),0):,}", C_GREEN),
        stat_para("Per Person",      f"{cur} {b.get('per_person',0):,}",     C_AMBER),
    ]]
    st_tbl = Table(stat_row, colWidths=[4.25*cm]*4)
    st_tbl.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (0, 0), C_DARK),
        ("BACKGROUND",    (1, 0), (1, 0), C_BLUE),
        ("BACKGROUND",    (2, 0), (2, 0), C_GREEN),
        ("BACKGROUND",    (3, 0), (3, 0), C_AMBER),
        ("ALIGN",         (0, 0), (-1, -1), "CENTER"),
        ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING",    (0, 0), (-1, -1), 10),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
    ]))
    elems += [st_tbl, _sp(0.2)]

    if bkd:
        hdr  = [["Category", f"Amount ({cur})", "% of Budget"]]
        rows = [
            [cat.replace("_", " ").title(), f"{cur} {v.get('amount',0):,}", f"{v.get('percentage',0)}%"]
            for cat, v in bkd.items()
        ]
        t = Table(hdr + rows, colWidths=[7*cm, 5*cm, 5*cm])
        t.setStyle(_tbl(C_GREEN))
        elems.append(t)

    tips = b.get("money_saving_tips", [])
    if tips:
        elems += [_sp(0.2), Paragraph(" Money-Saving Tips", st["hl"])]
        for tip in tips:
            elems.append(Paragraph(f" {tip}", st["small"]))
    return elems


def _sec_places(state: TripState, st: Dict) -> list:
    places = state.get("places_data", {}).get("places", [])
    if not places:
        return []

    elems = [_sp(0.25), Paragraph("  TOP ATTRACTIONS", st["section"]), _hr(C_TEAL)]
    hdr  = [["Attraction", "Category", "Rating", "Price Level"]]
    rows = [[
        Paragraph(p.get("name","")[:40], ParagraphStyle("pn", fontSize=9, fontName="Helvetica")),
        p.get("category","").title(),
        f" {p.get('rating',0)}",
        "" * max(p.get("price_level",1), 1),
    ] for p in places[:10]]
    t = Table(hdr + rows, colWidths=[7.5*cm, 3.5*cm, 3*cm, 3*cm])
    t.setStyle(_tbl(C_TEAL))
    elems.append(t)
    return elems


def _sec_packing(state: TripState, st: Dict) -> list:
    itin    = state.get("itinerary", {})
    weather = state.get("weather_data", {})
    items   = itin.get("packing_checklist") or weather.get("packing_suggestions") or []
    if not items:
        return []

    elems = [_sp(0.25), Paragraph("  PACKING CHECKLIST", st["section"]), _hr(C_AMBER)]
    rows = []
    for i in range(0, len(items), 2):
        rows.append([f"  {items[i]}", f"  {items[i+1]}" if i+1 < len(items) else ""])
    if rows:
        t = Table(rows, colWidths=[8.5*cm, 8.5*cm])
        t.setStyle(TableStyle([
            ("FONTNAME",      (0,0), (-1,-1), "Helvetica"),
            ("FONTSIZE",      (0,0), (-1,-1), 9),
            ("TEXTCOLOR",     (0,0), (-1,-1), C_DARK),
            ("TOPPADDING",    (0,0), (-1,-1), 4),
            ("BOTTOMPADDING", (0,0), (-1,-1), 4),
            ("ROWBACKGROUNDS",(0,0), (-1,-1), [WHITE, C_LIGHT]),
        ]))
        elems.append(t)
    return elems


def _sec_emergency(state: TripState, st: Dict) -> list:
    itin      = state.get("itinerary", {})
    emergency = itin.get("emergency_contacts", {
        "police": "100", "ambulance": "108", "tourist_helpline": "1363"
    })

    elems = [_sp(0.25), Paragraph("  EMERGENCY CONTACTS", st["section"]), _hr(C_RED)]
    rows = [[f"  {k.replace('_',' ').title()}", str(v)] for k, v in emergency.items()]
    t = Table(rows, colWidths=[8.5*cm, 8.5*cm])
    t.setStyle(TableStyle([
        ("FONTNAME",      (0,0), (-1,-1), "Helvetica"),
        ("FONTSIZE",      (0,0), (-1,-1), 10),
        ("FONTNAME",      (0,0), (0,-1), "Helvetica-Bold"),
        ("TEXTCOLOR",     (0,0), (0,-1), C_DARK),
        ("TEXTCOLOR",     (1,0), (1,-1), C_RED),
        ("TOPPADDING",    (0,0), (-1,-1), 6),
        ("BOTTOMPADDING", (0,0), (-1,-1), 6),
        ("GRID",          (0,0), (-1,-1), 0.5, colors.HexColor("#fecaca")),
        ("BACKGROUND",    (0,0), (-1,-1), colors.HexColor("#fef2f2")),
    ]))
    elems += [t, _sp(0.4)]
    elems.append(Paragraph(
        "Generated by AI Trip Planner  |  Powered by LangGraph + Groq LLM",
        st["footer"]))
    return elems
