from flask import Flask, jsonify, request, redirect, url_for
from app.models import url_storage
from app.utils import generate_short_code, validate_url, normalize_url, is_safe_url

app = Flask(__name__)


@app.route('/')
def health_check():
    return jsonify({
        "status": "healthy",
        "service": "URL Shortener API"
    })


@app.route('/api/health')
def api_health():
    return jsonify({
        "status": "ok",
        "message": "URL Shortener API is running"
    })


@app.route('/api/shorten', methods=['POST'])
def shorten_url():
    """
    Shorten a URL endpoint.
    Accepts a long URL and returns a short code.
    """
    try:
        # Get JSON data from request
        if not request.is_json:
            return jsonify({
                "error": "Content-Type must be application/json"
            }), 400
        
        data = request.get_json()
        if not data or 'url' not in data:
            return jsonify({
                "error": "Missing 'url' field in request body"
            }), 400
        
        original_url = data['url'].strip()
        
        # Validate URL
        if not original_url:
            return jsonify({
                "error": "URL cannot be empty"
            }), 400
        
        # Normalize URL (add https:// if missing)
        normalized_url = normalize_url(original_url)
        
        # Validate URL format
        if not validate_url(normalized_url):
            return jsonify({
                "error": "Invalid URL format"
            }), 400
        
        # Basic security check
        if not is_safe_url(normalized_url):
            return jsonify({
                "error": "URL not allowed for security reasons"
            }), 400
        
        # Generate unique short code
        used_codes = set(url_storage.get_all_entries().keys())
        short_code = generate_short_code(6, used_codes)
        
        # Store the URL mapping
        try:
            url_entry = url_storage.store_url(normalized_url, short_code)
        except ValueError as e:
            # This should be very rare due to our unique code generation
            return jsonify({
                "error": str(e)
            }), 409
        
        # Return success response
        short_url = url_for('redirect_to_url', short_code=short_code, _external=True)
        return jsonify({
            "short_code": short_code,
            "short_url": short_url
        }), 201
    
    except Exception as e:
        return jsonify({
            "error": "Internal server error"
        }), 500


@app.route('/<short_code>')
def redirect_to_url(short_code):
    """
    Redirect to original URL using short code.
    Also tracks click count.
    """
    try:
        # Validate short code format (6 alphanumeric characters)
        if not short_code or len(short_code) != 6 or not short_code.isalnum():
            return jsonify({
                "error": "Invalid short code format"
            }), 404
        
        # Get URL entry
        url_entry = url_storage.get_url_entry(short_code)
        if not url_entry:
            return jsonify({
                "error": "Short code not found"
            }), 404
        
        # Increment click count
        url_storage.increment_clicks(short_code)
        
        # Redirect to original URL
        return redirect(url_entry.original_url, code=302)
    
    except Exception as e:
        return jsonify({
            "error": "Internal server error"
        }), 500


@app.route('/api/stats/<short_code>')
def get_stats(short_code):
    """
    Get analytics for a short code.
    Returns click count, creation timestamp, and original URL.
    """
    try:
        # Validate short code format
        if not short_code or len(short_code) != 6 or not short_code.isalnum():
            return jsonify({
                "error": "Invalid short code format"
            }), 404
        
        # Get URL entry
        url_entry = url_storage.get_url_entry(short_code)
        if not url_entry:
            return jsonify({
                "error": "Short code not found"
            }), 404
        
        # Return analytics data
        return jsonify(url_entry.to_dict()), 200
    
    except Exception as e:
        return jsonify({
            "error": "Internal server error"
        }), 500


@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors."""
    return jsonify({
        "error": "Endpoint not found"
    }), 404


@app.errorhandler(405)
def method_not_allowed(error):
    """Handle method not allowed errors."""
    return jsonify({
        "error": "Method not allowed"
    }), 405


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)