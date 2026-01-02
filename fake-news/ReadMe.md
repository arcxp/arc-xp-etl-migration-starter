# Fake-News Mock CMS API

The `fake-news` service is a **mock CMS API** built with FastAPI that simulates a content management system's data export. It serves as a stand-in for your actual CMS during development and testing of the ETL adapter.

This service generates realistic-looking news articles with randomized content, allowing you to test the ETL pipeline without needing access to your production CMS.

- **Development**: Test the ETL adapter locally without connecting to a real CMS
- **Testing**: Provides consistent test data with known characteristics
- **Error Handling**: Includes error fixtures to test failure scenarios
- **Template**: Serves as a reference for the data structure your CMS should provide

## Running the Service

### Prerequisites

1. **Create and activate a virtual environment** (if not already done):
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

2. **Install the project dependencies** (the `faker` library is required):
   ```bash
   pip install -r requirements.txt
   ```

### Start the Server

From the project root directory:

```bash
fastapi dev fake-news/main.py
```

The service will start on `http://127.0.0.1:8000/`. Leave this terminal running to keep the Rest API serving fake-news source content.

### View the API

- **Root endpoint**: `http://127.0.0.1:8000/` - Returns a list of articles
- **API docs**: `http://127.0.0.1:8000/docs` - Interactive API documentation (Swagger UI)
- **Alternative docs**: `http://127.0.0.1:8000/redoc` - ReDoc documentation


```fastapi dev fake-news/main.py```

![](../documentation/fake-news-fastapi-screenshot.jpg)


## Generated Content

The service generates a variety of article types using the [Faker](https://faker.readthedocs.io/) library:

### Article Types

1. **Standard Articles** - Full articles with headline, content, author, hero image, etc.
2. **Articles without Blurb** - Articles missing the optional blurb field
3. **Articles without Author** - Articles missing author information
4. **Articles without Hero** - Articles without a featured image
5. **HTML Content Articles** - Articles with HTML-formatted content (uses `StoryConverterHTMLBody`)
6. **Recipe Articles** - Recipe content with ingredients and steps (uses `StoryConverterRecipeBody`)

### Content Fields

Each article includes:

- `headline` - Article headline (required)
- `publish_date` - ISO format datetime string
- `many_lines_of_content` - Array of text content (may include image URLs)
- `url` - Canonical URL for the article
- `section` - Section name (e.g., "Politics", "Business", "Tech")
- `blurb` - Optional article description
- `author` - Author name and organization (e.g., "John Doe, Reuters")
- `hero` - Optional hero/featured image URL
- `extra_properties` - Metadata including:
  - `identifier` - Unique UUID for the article
  - `num_content_elements` - Count of content elements

### Content Variations

- **Random content length**: 3-10 content paragraphs per article
- **Random image placement**: Images may be embedded within article content
- **Random sections**: Articles assigned to various news sections
- **Random dates**: Articles have various publish dates

## Error Fixtures

The service includes two error fixtures that are automatically inserted into the article list to test error handling:

### 1. Identification Error (`fake_news_error_identify_source.json`)

**Position**: Inserted at index 2

**Purpose**: Tests error handling when content cannot be identified

**Characteristics**:
- Missing `headline` and `url` fields (required for story identification)
- Missing `many_lines_of_content` (empty object)
- Will cause `UnidentifiedContentException` in the identify step

### 2. Conversion Error (`fake_news_error_during_conversion.json`)

**Position**: Inserted at index 5

**Purpose**: Tests error handling during story conversion

**Characteristics**:
- Invalid `publish_date` format (`"not-a-valid-date-format"`)
- Missing `extra_properties` (causes `AttributeError` in converters)
- Will cause conversion to fail, testing the workflow's error handling

## Integration with ETL Adapter

### Standalone Adapter

The standalone adapter (`adapter/extract.py`) connects to this service:

```python
source_url = "http://127.0.0.1:8000/"
```

### Temporal Adapter

The Temporal adapter (`adapter_temporal/activities.py`) uses the `EXTRACT_API_URL` environment variable, which defaults to `http://127.0.0.1:8000/`.

### Customization

When adapting this template for your CMS:

1. **Replace the API endpoint** in `adapter/extract.py` or set `EXTRACT_API_URL` environment variable
2. **Match your CMS structure** - Ensure your CMS returns data in a similar format
3. **Update field mappings** - The converters expect specific field names (see `CUSTOMIZATION_GUIDE.md`)



## Notes

- The service generates **new random content on each request** - content will vary between API calls
- Error fixtures are **always inserted** at the same positions for consistent testing
- The service is **stateless** - no data is persisted between requests
- Content is generated **synchronously** - may be slow for very large datasets

## Troubleshooting

### Port Already in Use

If port 8000 is already in use:

```bash
# Use a different port
fastapi dev fake-news/main.py --port 8001
```

Then update `EXTRACT_API_URL` in your `.env` file or `adapter/extract.py`.

### Missing Dependencies

If you get import errors:

```bash
pip install fastapi faker uvicorn
```

### Service Not Responding

1. Check that the service is running: `curl http://127.0.0.1:8000/`
2. Verify no firewall is blocking port 8000
3. Check FastAPI logs for error messages

## See Also

- `adapter/ReadMe.md` - Documentation for the standalone adapter
- `adapter_temporal/ReadMe.md` - Documentation for the Temporal adapter
- `CUSTOMIZATION_GUIDE.md` - Guide for customizing the adapter for your CMS

