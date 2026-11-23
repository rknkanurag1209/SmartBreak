"""
Break-Even Analysis System - Flask Application Server
Serves the clean single-page web interface, calculation API,
What-If analysis engine, and downloadable PDF business reports.
"""

import os
import sys
from flask import Flask, render_template, request, jsonify, send_file

# Add current directory to path
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from engine.financial_model import analyze_business, compute_what_if
from engine.pdf_report import build_pdf_report

app = Flask(
    __name__,
    template_folder=os.path.join(BASE_DIR, 'templates'),
    static_folder=os.path.join(BASE_DIR, 'static')
)


@app.route('/')
def index():
    """Serves the single-page application."""
    return render_template('index.html')


@app.route('/api/calculate', methods=['POST'])
def calculate():
    """
    Primary financial calculation endpoint.
    Executes Newton-Raphson numerical method for break-even & desired profit.
    Returns calculated financial statements, iteration logs, and chart coordinates.
    """
    try:
        data = request.get_json(force=True)
        if not data:
            return jsonify({'success': False, 'error': 'No input data received.'}), 400

        result = analyze_business(data)
        if not result['success']:
            return jsonify(result), 422

        return jsonify(result)
    except Exception as e:
        return jsonify({'success': False, 'error': f'Server calculation error: {str(e)}'}), 500


@app.route('/api/whatif', methods=['POST'])
def whatif():
    """
    What-If comparison endpoint.
    Compares baseline inputs against modified price, variable cost, or fixed overhead.
    """
    try:
        data = request.get_json(force=True)
        if not data:
            return jsonify({'success': False, 'error': 'No input data received.'}), 400

        baseline = data.get('baseline', {})
        modified = data.get('modified', {})

        result = compute_what_if(baseline, modified)
        if not result['success']:
            return jsonify(result), 422

        return jsonify(result)
    except Exception as e:
        return jsonify({'success': False, 'error': f'What-If comparison error: {str(e)}'}), 500


@app.route('/api/download-report', methods=['POST'])
def download_report():
    """
    Generates and streams down an executive PDF business report.
    """
    try:
        data = request.get_json(force=True)
        if not data:
            return jsonify({'success': False, 'error': 'No input data provided for report.'}), 400

        # If data is direct input params, run analysis first; if it's already analyzed, use it
        if 'results' in data and 'newton_raphson_break_even' in data:
            analysis = data
        else:
            analysis = analyze_business(data)
            if not analysis['success']:
                return jsonify({'success': False, 'error': analysis['error']}), 422

        pdf_stream = build_pdf_report(analysis)
        biz_slug = analysis.get('business_name', 'business').lower().replace(' ', '_')
        filename = f"BreakEven_Report_{biz_slug}.pdf"

        return send_file(
            pdf_stream,
            mimetype='application/pdf',
            as_attachment=True,
            download_name=filename
        )
    except Exception as e:
        return jsonify({'success': False, 'error': f'Report generation failed: {str(e)}'}), 500


if __name__ == '__main__':
    # Use the hosting platform's assigned port, with 5000 for local development.
    port = int(os.environ.get('PORT', '5000'))
    app.run(host='0.0.0.0', port=port, debug=False)
