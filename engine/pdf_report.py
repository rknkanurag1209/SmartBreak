"""
PDF Business Report Generation Engine
Uses ReportLab and Matplotlib to compile a clean, executive-ready PDF report
featuring Indian Rupee (₹) glyphs, financial summaries, Newton-Raphson iteration tables,
and an embedded high-resolution Break-Even chart.
"""

import io
import os
from datetime import datetime
from typing import Dict, Any, Optional

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, KeepTogether, HRFlowable
)

from .newton_raphson import format_inr
from .financial_model import evaluate_revenue, evaluate_total_cost, evaluate_profit

# Register system TrueType fonts with Indian Rupee symbol support
FONT_REGULAR = 'Helvetica'
FONT_BOLD = 'Helvetica-Bold'

try:
    segoe_path = 'C:/Windows/Fonts/segoeui.ttf'
    segoe_bold_path = 'C:/Windows/Fonts/segoeuib.ttf'
    if os.path.exists(segoe_path) and os.path.exists(segoe_bold_path):
        pdfmetrics.registerFont(TTFont('SegoeUI', segoe_path))
        pdfmetrics.registerFont(TTFont('SegoeUI-Bold', segoe_bold_path))
        FONT_REGULAR = 'SegoeUI'
        FONT_BOLD = 'SegoeUI-Bold'
except Exception:
    pass


def generate_chart_image_bytes(analysis: Dict[str, Any]) -> io.BytesIO:
    """Generates high-resolution Matplotlib chart as PNG bytes for PDF embedding."""
    inputs = analysis['inputs']
    F = inputs['fixed_cost']
    p = inputs['price']
    a = inputs['var_cost_a']
    b = inputs['var_cost_b']
    Q_be = analysis['results']['break_even_quantity']
    Q_exp = inputs['expected_quantity']
    Q_desired = analysis['results']['required_quantity_desired_profit']

    targets = [Q_be, Q_exp]
    if Q_desired and isinstance(Q_desired, (int, float)) and Q_desired > 0:
        targets.append(Q_desired)

    max_q = max(targets) if targets else 100.0
    upper_q = max(max_q * 1.45, 50.0)

    # Generate points
    num_pts = 80
    q_vals = [i * (upper_q / num_pts) for i in range(num_pts + 1)]
    rev_vals = [evaluate_revenue(q, p) for q in q_vals]
    tc_vals = [evaluate_total_cost(q, F, a, b) for q in q_vals]
    fc_vals = [F for _ in q_vals]

    be_rev = evaluate_revenue(Q_be, p)

    # Plot
    fig, ax = plt.subplots(figsize=(7.2, 3.8), dpi=200)
    fig.patch.set_facecolor('#ffffff')
    ax.set_facecolor('#fafafa')

    # Lines
    ax.plot(q_vals, rev_vals, label='Total Revenue R(Q)', color='#059669', linewidth=2.4)
    ax.plot(q_vals, tc_vals, label='Total Cost TC(Q)', color='#dc2626', linewidth=2.4)
    ax.plot(q_vals, fc_vals, label='Fixed Cost F', color='#64748b', linewidth=1.5, linestyle='--')

    # Break-Even Point
    ax.scatter([Q_be], [be_rev], color='#1e40af', s=90, zorder=6, label=f'Break-Even ({Q_be:,.1f} Units)')
    ax.annotate(
        f'BE Point\n{Q_be:,.1f} Units\n{format_inr(be_rev)}',
        xy=(Q_be, be_rev),
        xytext=(Q_be + (upper_q * 0.05), be_rev * 0.82),
        arrowprops=dict(facecolor='#1e40af', shrink=0.08, width=1.2, headwidth=6),
        fontsize=8.5,
        fontweight='bold',
        color='#1e3a8a',
        bbox=dict(boxstyle='round,pad=0.4', facecolor='#eff6ff', edgecolor='#93c5fd', alpha=0.95)
    )

    # Expected Quantity Point
    if Q_exp > 0:
        exp_rev = evaluate_revenue(Q_exp, p)
        ax.scatter([Q_exp], [exp_rev], color='#7c3aed', s=80, marker='D', zorder=6, label=f'Expected ({Q_exp:,.1f} Units)')

    # Labels and Titles
    ax.set_title('Break-Even Analysis: Revenue vs Total Production Cost', fontsize=11, fontweight='bold', color='#0f172a', pad=10)
    ax.set_xlabel('Production Quantity (Units)', fontsize=9, fontweight='bold', color='#1e293b')
    ax.set_ylabel('Financial Amount (₹)', fontsize=9, fontweight='bold', color='#1e293b')

    # Format axis numbers with commas
    ax.get_xaxis().set_major_formatter(matplotlib.ticker.FuncFormatter(lambda x, p: f'{x:,.0f}'))
    ax.get_yaxis().set_major_formatter(matplotlib.ticker.FuncFormatter(lambda y, p: f'₹{y:,.0f}'))

    ax.grid(True, linestyle=':', alpha=0.6, color='#cbd5e1')
    ax.legend(loc='upper left', frameon=True, facecolor='#ffffff', edgecolor='#cbd5e1', fontsize=8)

    plt.tight_layout()
    buf = io.BytesIO()
    plt.savefig(buf, format='png', bbox_inches='tight', dpi=200)
    plt.close(fig)
    buf.seek(0)
    return buf


def build_pdf_report(analysis: Dict[str, Any]) -> io.BytesIO:
    """Builds a complete, executive PDF report stream from the analysis dictionary."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=32,
        rightMargin=32,
        topMargin=28,
        bottomMargin=28
    )

    styles = getSampleStyleSheet()

    # Custom styles
    title_style = ParagraphStyle(
        'DocTitle',
        fontName=FONT_BOLD,
        fontSize=18,
        leading=22,
        textColor=colors.HexColor('#0f172a'),
        alignment=0
    )
    subtitle_style = ParagraphStyle(
        'DocSubtitle',
        fontName=FONT_REGULAR,
        fontSize=10,
        leading=14,
        textColor=colors.HexColor('#475569')
    )
    section_h1 = ParagraphStyle(
        'SectionH1',
        fontName=FONT_BOLD,
        fontSize=12,
        leading=16,
        textColor=colors.HexColor('#1e3a8a'),
        spaceBefore=10,
        spaceAfter=6
    )
    body_style = ParagraphStyle(
        'BodyDark',
        fontName=FONT_REGULAR,
        fontSize=9,
        leading=13,
        textColor=colors.HexColor('#1e293b')
    )
    bold_style = ParagraphStyle(
        'BoldDark',
        fontName=FONT_BOLD,
        fontSize=9,
        leading=13,
        textColor=colors.HexColor('#0f172a')
    )
    table_cell = ParagraphStyle(
        'TableCell',
        fontName=FONT_REGULAR,
        fontSize=8.5,
        leading=11,
        textColor=colors.HexColor('#1e293b')
    )
    table_cell_bold = ParagraphStyle(
        'TableCellBold',
        fontName=FONT_BOLD,
        fontSize=8.5,
        leading=11,
        textColor=colors.HexColor('#0f172a')
    )
    table_header = ParagraphStyle(
        'TableHeader',
        fontName=FONT_BOLD,
        fontSize=8.5,
        leading=11,
        textColor=colors.white
    )
    status_profit_style = ParagraphStyle(
        'StatusProfit',
        fontName=FONT_BOLD,
        fontSize=10,
        leading=13,
        textColor=colors.HexColor('#065f46')
    )
    status_loss_style = ParagraphStyle(
        'StatusLoss',
        fontName=FONT_BOLD,
        fontSize=10,
        leading=13,
        textColor=colors.HexColor('#991b1b')
    )

    story = []

    # 1. Header Banner
    biz_name = analysis.get('business_name', 'Business Analysis')
    prod_name = analysis.get('product_name', 'Commercial Product')
    now_str = datetime.now().strftime('%d %b %Y, %I:%M %p')

    header_table_data = [
        [
            Paragraph("BREAK-EVEN ANALYSIS SYSTEM", title_style),
            Paragraph(f"<b>Generated:</b> {now_str}", subtitle_style)
        ],
        [
            Paragraph(f"<b>Business:</b> {biz_name} &nbsp;|&nbsp; <b>Product:</b> {prod_name}", subtitle_style),
            Paragraph("<b>Currency:</b> Indian Rupee (₹)", subtitle_style)
        ]
    ]
    header_table = Table(header_table_data, colWidths=[370, 160])
    header_table.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('ALIGN', (1,0), (1,-1), 'RIGHT'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 2),
        ('TOPPADDING', (0,0), (-1,-1), 2),
    ]))
    story.append(header_table)
    story.append(Spacer(1, 4))
    story.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor('#1e3a8a'), spaceAfter=8, spaceBefore=4))

    # 2. Executive Status Box
    status = analysis['results']['status']
    is_profit = status['code'] == 'PROFIT'
    box_bg = colors.HexColor('#ecfdf5') if is_profit else (colors.HexColor('#fef2f2') if status['code'] == 'LOSS' else colors.HexColor('#f8fafc'))
    box_border = colors.HexColor('#10b981') if is_profit else (colors.HexColor('#ef4444') if status['code'] == 'LOSS' else colors.HexColor('#64748b'))
    status_style = status_profit_style if is_profit else (status_loss_style if status['code'] == 'LOSS' else bold_style)

    status_data = [
        [
            Paragraph(f"<b>OPERATIONAL STATUS:</b> {status['label'].upper()}", status_style)
        ],
        [
            Paragraph(status['description'], body_style)
        ]
    ]
    status_table = Table(status_data, colWidths=[530])
    status_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), box_bg),
        ('BOX', (0,0), (-1,-1), 1, box_border),
        ('PADDING', (0,0), (-1,-1), 7),
    ]))
    story.append(status_table)
    story.append(Spacer(1, 8))

    # 3. Two-Column Layout: Inputs & Key Results
    story.append(Paragraph("1. Financial Inputs & Selected Cost Model", section_h1))
    inputs_f = analysis['inputs']['formatted']
    model_name = "Linear Cost Model (VC = aQ)" if analysis['cost_model'] == 'linear' else "Nonlinear Cost Model (VC = aQ + bQ²)"

    inputs_table_data = [
        [Paragraph("Parameter", table_header), Paragraph("Value", table_header)],
        [Paragraph("Cost Structure Model", table_cell), Paragraph(model_name, table_cell_bold)],
        [Paragraph("Monthly Fixed Cost (F)", table_cell), Paragraph(inputs_f['fixed_cost'], table_cell)],
        [Paragraph("Selling Price per Unit (p)", table_cell), Paragraph(inputs_f['price'], table_cell)],
        [Paragraph("Variable Cost per Unit (a)", table_cell), Paragraph(inputs_f['var_cost_a'], table_cell)],
    ]
    if analysis['cost_model'] == 'nonlinear':
        inputs_table_data.append([
            Paragraph("Nonlinear Coefficient (b)", table_cell),
            Paragraph(inputs_f['var_cost_b'], table_cell)
        ])
    inputs_table_data.extend([
        [Paragraph("Expected Sales Volume (Q)", table_cell), Paragraph(inputs_f['expected_quantity'], table_cell)],
        [Paragraph("Desired Target Profit", table_cell), Paragraph(inputs_f['desired_profit'], table_cell)]
    ])

    inputs_table = Table(inputs_table_data, colWidths=[150, 105])
    inputs_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1e3a8a')),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#f8fafc')]),
        ('PADDING', (0,0), (-1,-1), 4),
    ]))

    # Key Results Table
    results_f = analysis['results']['formatted']
    results_table_data = [
        [Paragraph("Financial Metric", table_header), Paragraph("Calculated Result", table_header)],
        [Paragraph("<b>Break-Even Quantity (Q_be)</b>", table_cell), Paragraph(f"<b>{results_f['break_even_quantity']}</b>", table_cell_bold)],
        [Paragraph("Break-Even Turnover (Revenue)", table_cell), Paragraph(results_f['break_even_revenue'], table_cell)],
        [Paragraph("Expected Total Revenue", table_cell), Paragraph(results_f['expected_revenue'], table_cell)],
        [Paragraph("Expected Variable Cost", table_cell), Paragraph(results_f['expected_variable_cost'], table_cell)],
        [Paragraph("Expected Total Production Cost", table_cell), Paragraph(results_f['expected_total_cost'], table_cell)],
        [Paragraph("<b>Expected Net Profit / (Loss)</b>", table_cell), Paragraph(f"<b>{results_f['expected_profit_loss']}</b>", table_cell_bold)],
        [Paragraph("<b>Required for Desired Profit</b>", table_cell), Paragraph(f"<b>{results_f['required_quantity_desired_profit']}</b>", table_cell_bold)],
        [Paragraph("Unit Contribution Margin (p - a)", table_cell), Paragraph(results_f['unit_contribution_margin'], table_cell)],
        [Paragraph("Contribution Margin Ratio", table_cell), Paragraph(results_f['cm_ratio'], table_cell)],
        [Paragraph("Margin of Safety (Units)", table_cell), Paragraph(results_f['margin_of_safety_units'], table_cell)],
    ]
    results_table = Table(results_table_data, colWidths=[155, 110])
    results_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#0f172a')),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#f8fafc')]),
        ('PADDING', (0,0), (-1,-1), 4),
    ]))

    side_by_side = Table([[inputs_table, results_table]], colWidths=[260, 270])
    side_by_side.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('LEFTPADDING', (0,0), (-1,-1), 0),
        ('RIGHTPADDING', (0,0), (-1,-1), 0),
    ]))
    story.append(side_by_side)
    story.append(Spacer(1, 10))

    # 4. Embedded Chart
    story.append(Paragraph("2. Break-Even Financial Analysis Graph", section_h1))
    chart_buf = generate_chart_image_bytes(analysis)
    chart_img = Image(chart_buf, width=7.1*inch, height=3.2*inch)
    story.append(chart_img)
    story.append(Spacer(1, 8))

    # 5. Newton-Raphson Iteration Summary
    story.append(KeepTogether([
        Paragraph("3. Newton-Raphson Numerical Method Convergence Log", section_h1),
        Paragraph(
            "The calculation engine implemented the exact Newton-Raphson iteration: "
            "<b>Q<sub>n+1</sub> = Q<sub>n</sub> - f(Q<sub>n</sub>) / f'(Q<sub>n</sub>)</b>, "
            f"where f(Q) = (p - a)Q - bQ² - F. Convergence tolerance: 10<sup>-5</sup>.",
            body_style
        ),
        Spacer(1, 4)
    ]))

    nr_be = analysis.get('newton_raphson_break_even', {})
    if nr_be and nr_be.get('success'):
        nr_table_data = [
            [
                Paragraph("Step (n)", table_header),
                Paragraph("Q<sub>n</sub> (Current)", table_header),
                Paragraph("f(Q<sub>n</sub>) [Net Profit]", table_header),
                Paragraph("f'(Q<sub>n</sub>) [Slope]", table_header),
                Paragraph("Q<sub>n+1</sub> (Next)", table_header),
                Paragraph("Step Error", table_header)
            ]
        ]
        for row in nr_be['history']:
            nr_table_data.append([
                Paragraph(str(row['iteration']), table_cell),
                Paragraph(f"{row['Q_current']:,.4f}", table_cell),
                Paragraph(format_inr(row['f_Q']), table_cell),
                Paragraph(f"{row['df_Q']:,.4f}", table_cell),
                Paragraph(f"{row['Q_next']:,.4f}", table_cell),
                Paragraph(f"{row['error']:,.4f}", table_cell),
            ])

        nr_table = Table(nr_table_data, colWidths=[45, 95, 105, 95, 95, 95])
        nr_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1e3a8a')),
            ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
            ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#f8fafc')]),
            ('PADDING', (0,0), (-1,-1), 3),
            ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ]))
        story.append(nr_table)
        story.append(Spacer(1, 4))
        story.append(Paragraph(
            f"<b>Break-Even Result:</b> Successfully converged to <b>{nr_be['root']:,.2f} Units</b> in {nr_be['iterations']} iterations.",
            body_style
        ))

    # Desired Profit NR Log if available
    nr_profit = analysis.get('newton_raphson_desired_profit')
    if nr_profit and nr_profit.get('success'):
        story.append(Spacer(1, 6))
        story.append(Paragraph(
            f"<b>Desired Profit Target ({inputs_f['desired_profit']}) Convergence:</b> "
            f"Converged to <b>{nr_profit['root']:,.2f} Units</b> in {nr_profit['iterations']} iterations.",
            body_style
        ))

    # 6. Final Business Summary and Recommendations
    story.append(Spacer(1, 8))
    story.append(Paragraph("4. Executive Business Summary & Decision Guidance", section_h1))
    
    Q_be_val = analysis['results']['break_even_quantity']
    exp_q_val = analysis['inputs']['expected_quantity']
    exp_prof_val = analysis['results']['expected_profit_loss']
    cm_val = analysis['results']['unit_contribution_margin']
    
    summary_text = (
        f"For <b>{biz_name}</b> producing <b>{prod_name}</b>, the critical operational threshold is "
        f"<b>{Q_be_val:,.2f} units per month</b>. At this volume, total revenue precisely offsets monthly fixed overheads "
        f"({inputs_f['fixed_cost']}) and cumulative variable production costs.<br/><br/>"
    )
    if exp_q_val >= Q_be_val:
        summary_text += (
            f"<b>Positive Viability:</b> Your expected sales volume of {exp_q_val:,.2f} units delivers a healthy margin of safety "
            f"of {analysis['results']['formatted']['margin_of_safety_units']} ({analysis['results']['formatted']['margin_of_safety_percent']}). "
            f"Each unit sold beyond break-even contributes {format_inr(cm_val)} directly to net bottom-line profit. "
            f"Your expected monthly net profit stands at <b>{format_inr(exp_prof_val)}</b>."
        )
    else:
        summary_text += (
            f"<b>Risk Advisory:</b> Your planned sales volume of {exp_q_val:,.2f} units falls short of break-even by "
            f"{Q_be_val - exp_q_val:,.2f} units, leading to a projected monthly loss of <b>{format_inr(abs(exp_prof_val))}</b>. "
            f"To attain profitability, consider: (1) Increasing unit price from {inputs_f['price']}, (2) Negotiating raw material costs "
            f"below {inputs_f['var_cost_a']}, or (3) Streamlining monthly fixed overheads."
        )

    summary_box = Table([[Paragraph(summary_text, body_style)]], colWidths=[530])
    summary_box.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#f8fafc')),
        ('BOX', (0,0), (-1,-1), 1, colors.HexColor('#cbd5e1')),
        ('PADDING', (0,0), (-1,-1), 8),
    ]))
    story.append(summary_box)

    doc.build(story)
    buffer.seek(0)
    return buffer
