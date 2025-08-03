import pytest
import json
from app.main import app
from app.models import url_storage


@pytest.fixture
def client():
    app.config['TESTING'] = True
    with app.test_client() as client:
        # Clear storage before each test
        url_storage._url_map.clear()
        yield client


def test_health_check(client):
    """Test the health check endpoint."""
    response = client.get('/')
    assert response.status_code == 200
    data = response.get_json()
    assert data['status'] == 'healthy'
    assert data['service'] == 'URL Shortener API'


def test_api_health(client):
    """Test the API health endpoint."""
    response = client.get('/api/health')
    assert response.status_code == 200
    data = response.get_json()
    assert data['status'] == 'ok'
    assert 'URL Shortener API is running' in data['message']


def test_shorten_url_success(client):
    """Test successful URL shortening."""
    test_url = "https://www.example.com/very/long/url"
    response = client.post('/api/shorten',
                          data=json.dumps({'url': test_url}),
                          content_type='application/json')
    
    assert response.status_code == 201
    data = response.get_json()
    assert 'short_code' in data
    assert 'short_url' in data
    assert len(data['short_code']) == 6
    assert data['short_code'].isalnum()
    # The short_url should contain the short_code
    assert data['short_code'] in data['short_url']
    assert data['short_url'].startswith('http://localhost')


def test_shorten_url_missing_json(client):
    """Test shortening with missing JSON content type."""
    response = client.post('/api/shorten',
                          data='{"url": "https://example.com"}')
    
    assert response.status_code == 400
    data = response.get_json()
    assert 'Content-Type must be application/json' in data['error']


def test_shorten_url_missing_url_field(client):
    """Test shortening with missing URL field."""
    response = client.post('/api/shorten',
                          data=json.dumps({'not_url': 'https://example.com'}),
                          content_type='application/json')
    
    assert response.status_code == 400
    data = response.get_json()
    assert 'Missing \'url\' field' in data['error']


def test_shorten_url_empty_url(client):
    """Test shortening with empty URL."""
    response = client.post('/api/shorten',
                          data=json.dumps({'url': ''}),
                          content_type='application/json')
    
    assert response.status_code == 400
    data = response.get_json()
    assert 'URL cannot be empty' in data['error']


def test_shorten_url_invalid_format(client):
    """Test shortening with invalid URL format."""
    invalid_urls = [
        'not-a-url',
        'ftp://example.com',
        'javascript:alert(1)',
        'data:text/html,<script>alert(1)</script>'
    ]
    
    for invalid_url in invalid_urls:
        response = client.post('/api/shorten',
                              data=json.dumps({'url': invalid_url}),
                              content_type='application/json')
        
        assert response.status_code == 400
        data = response.get_json()
        assert 'Invalid URL format' in data['error']


def test_shorten_url_unsafe_url(client):
    """Test shortening with unsafe URLs."""
    unsafe_urls = [
        'http://localhost/test',
        'https://127.0.0.1/test',
        'http://0.0.0.0/test'
    ]
    
    for unsafe_url in unsafe_urls:
        response = client.post('/api/shorten',
                              data=json.dumps({'url': unsafe_url}),
                              content_type='application/json')
        
        assert response.status_code == 400
        data = response.get_json()
        assert 'URL not allowed for security reasons' in data['error']


def test_redirect_to_url_success(client):
    """Test successful redirect to original URL."""
    # First, shorten a URL
    test_url = "https://www.example.com/test"
    shorten_response = client.post('/api/shorten',
                                  data=json.dumps({'url': test_url}),
                                  content_type='application/json')
    
    assert shorten_response.status_code == 201
    short_code = shorten_response.get_json()['short_code']
    
    # Then, test redirect
    redirect_response = client.get(f'/{short_code}')
    assert redirect_response.status_code == 302
    assert redirect_response.location == test_url


def test_redirect_invalid_short_code(client):
    """Test redirect with invalid short code."""
    # Test non-existent short code (but valid format)
    response = client.get('/abc123')  # Valid format but doesn't exist
    assert response.status_code == 404
    data = response.get_json()
    assert 'Short code not found' in data['error']
    
    # Test invalid format - too long
    response = client.get('/nonexistent')
    assert response.status_code == 404
    data = response.get_json()
    assert 'Invalid short code format' in data['error']
    
    # Test invalid format - too short
    response = client.get('/abc')  # Too short
    assert response.status_code == 404
    data = response.get_json()
    assert 'Invalid short code format' in data['error']
    
    # Test invalid format - invalid characters
    response = client.get('/abc123!')  # Invalid characters
    assert response.status_code == 404
    data = response.get_json()
    assert 'Invalid short code format' in data['error']


def test_stats_endpoint_success(client):
    """Test successful stats retrieval."""
    # First, shorten a URL
    test_url = "https://www.example.com/stats-test"
    shorten_response = client.post('/api/shorten',
                                  data=json.dumps({'url': test_url}),
                                  content_type='application/json')
    
    assert shorten_response.status_code == 201
    short_code = shorten_response.get_json()['short_code']
    
    # Get initial stats
    stats_response = client.get(f'/api/stats/{short_code}')
    assert stats_response.status_code == 200
    stats_data = stats_response.get_json()
    
    assert stats_data['url'] == test_url
    assert stats_data['clicks'] == 0
    assert stats_data['short_code'] == short_code
    assert 'created_at' in stats_data
    
    # Use the short URL to increment clicks
    client.get(f'/{short_code}')
    client.get(f'/{short_code}')
    
    # Check updated stats
    stats_response = client.get(f'/api/stats/{short_code}')
    assert stats_response.status_code == 200
    updated_stats = stats_response.get_json()
    assert updated_stats['clicks'] == 2


def test_stats_endpoint_not_found(client):
    """Test stats endpoint with non-existent short code."""
    # Test valid format but non-existent code
    response = client.get('/api/stats/abc123')
    assert response.status_code == 404
    data = response.get_json()
    assert 'Short code not found' in data['error']
    
    # Test invalid format
    response = client.get('/api/stats/nonexist')  # Too long
    assert response.status_code == 404
    data = response.get_json()
    assert 'Invalid short code format' in data['error']


def test_stats_endpoint_invalid_format(client):
    """Test stats endpoint with invalid short code format."""
    response = client.get('/api/stats/abc')  # Too short
    assert response.status_code == 404
    data = response.get_json()
    assert 'Invalid short code format' in data['error']


def test_concurrent_clicks_tracking(client):
    """Test that click tracking works correctly with multiple requests."""
    # Shorten a URL
    test_url = "https://www.example.com/concurrent-test"
    shorten_response = client.post('/api/shorten',
                                  data=json.dumps({'url': test_url}),
                                  content_type='application/json')
    
    short_code = shorten_response.get_json()['short_code']
    
    # Simulate multiple clicks
    click_count = 5
    for _ in range(click_count):
        response = client.get(f'/{short_code}')
        assert response.status_code == 302
    
    # Verify click count
    stats_response = client.get(f'/api/stats/{short_code}')
    stats_data = stats_response.get_json()
    assert stats_data['clicks'] == click_count


def test_url_normalization(client):
    """Test that URLs are properly normalized."""
    # Test URL without protocol
    test_url = "www.example.com/test"
    response = client.post('/api/shorten',
                          data=json.dumps({'url': test_url}),
                          content_type='application/json')
    
    assert response.status_code == 201
    short_code = response.get_json()['short_code']
    
    # Check that it was normalized to https
    stats_response = client.get(f'/api/stats/{short_code}')
    stats_data = stats_response.get_json()
    assert stats_data['url'] == 'https://www.example.com/test'


def test_multiple_urls_same_destination(client):
    """Test that the same URL can be shortened multiple times with different codes."""
    test_url = "https://www.example.com/same-url"
    
    # Shorten the same URL twice
    response1 = client.post('/api/shorten',
                           data=json.dumps({'url': test_url}),
                           content_type='application/json')
    response2 = client.post('/api/shorten',
                           data=json.dumps({'url': test_url}),
                           content_type='application/json')
    
    assert response1.status_code == 201
    assert response2.status_code == 201
    
    short_code1 = response1.get_json()['short_code']
    short_code2 = response2.get_json()['short_code']
    
    # Should get different short codes
    assert short_code1 != short_code2
    
    # Both should redirect to the same URL
    redirect1 = client.get(f'/{short_code1}')
    redirect2 = client.get(f'/{short_code2}')
    
    assert redirect1.status_code == 302
    assert redirect2.status_code == 302
    assert redirect1.location == test_url
    assert redirect2.location == test_url


def test_error_handlers(client):
    """Test custom error handlers."""
    # Test 404 for non-existent endpoint
    response = client.get('/api/nonexistent')
    assert response.status_code == 404
    data = response.get_json()
    assert 'Endpoint not found' in data['error']
    
    # Test 405 for wrong method
    response = client.put('/api/shorten')
    assert response.status_code == 405
    data = response.get_json()
    assert 'Method not allowed' in data['error']