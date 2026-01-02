# Customization Guide

This guide helps you identify the key areas to customize when adapting this ETL adapter template for your own CMS source.

## Quick Start Checklist

- [ ] **Extract** - Update `adapter/extract.py` to connect to your CMS API
- [ ] **Identify** - Modify `adapter/identify.py` to recognize your content types
- [ ] **Convert (content_elements)** - **CRITICAL** - Almost everyone needs to customize `set_content_elements()` or subclass `StoryConverter`
- [ ] **Convert (additional fields)** - Add ANS field methods for fields your organization needs
- [ ] **Convert (custom converters)** - Create additional converter classes if needed
- [ ] **Register Converters** - Add custom converters to `CONVERTER_CLASSES` in `adapter_temporal/activities.py`
- [ ] **Inventory** - Adjust `adapter/inventory.py` schema if needed
- [ ] **Source System Name** - Update "fake-news" references to your CMS name
- [ ] **Environment Variables** - Set `ORG`, `ENV`, `WEBSITE`, `BEARER_TOKEN`

## Detailed Customization Points

### 1. Extract Function (`adapter/extract.py`)

**File:** `adapter/extract.py`  
**Function:** `extract_cms_source()`

**What to customize:**
- API endpoint URL
- Authentication method (if required)
- Request parameters or headers
- Response parsing logic

**Example:**
```python
def extract_cms_source():
    # TODO: Replace with your CMS API endpoint
    source_url = "https://your-cms-api.com/content"
    
    # TODO: Add authentication if needed
    headers = {"Authorization": "Bearer YOUR_TOKEN"}
    
    req = requests.get(source_url, headers=headers)
    if req.ok:
        return_data = req.json()
    return return_data
```

### 2. Identify Content Type (`adapter/identify.py`)

**File:** `adapter/identify.py`  
**Function:** `identify_content_type()`

**What to customize:**
- Content type detection logic based on your source data structure
- Field names that identify stories, images, videos, etc.
- Converter selection logic
- ANS ID generation source (what unique identifier to use)

**Key areas:**
- **Story identification** - Update field names that identify stories
- **Image identification** - Update how images are detected
- **Additional content types** - Add your custom content types here
- **ANS ID generation** - Update `set_ans_id()` to use your unique identifiers

**Example:**
```python
def identify_content_type(content_item: ContentItem, org: str):
    content = content_item.content
    
    # TODO: Update these field names to match your CMS structure
    # Example: if your CMS uses "title" instead of "headline"
    if content.get("title") and content.get("canonical_url"):
        content_item.arc_xp_type = ContentTypeArcXP.STORY.value
        # ... rest of logic
```

### 3. Transform/Convert Functions (`adapter/convert_story.py`)

**File:** `adapter/convert_story.py`  
**Class:** `StoryConverter` and subclasses

**What to customize:**
This is not a complete list of the methods in this repository that you will likely customize, but a selection of the first places in which to start. You will likely add new methods also, to add transformations for other ANS fields that your organization requires.
- **`base_ans` property:** Update `source.system` from "fake-news" to your CMS name
- **`set_headline()`:** Map your headline field name
- **`set_publish()`:** Adjust date format parsing if needed
- **`set_section()`:** Map your section field
- **`set_content_elements()`:** **CRITICAL** -  Everyone needs to customize this. `content_elements` are the body of your story and contain lists, embeds and other formatting that will be unique to your organization's prior CMS.
- **`set_credits()`:** Map author/credit fields
- **`set_canonical_url()`:** Map URL field

**Key methods to review:**
- All `set_*()` methods map source fields to ANS fields
- Each method has a comment explaining what it does
- Look for `self.source_data.get("field_name")` - these are your customization points

**Example:**
```python
def set_headline(self, text: str = ""):
    # TODO: Update "headline" to match your CMS field name
    self.ans["headlines"]["basic"] = (
        text if text else self.source_data.get("title", "")  # Changed "headline" to "title"
    )
```

#### Creating Custom Converters

**Most developers will need to:**
1. **Subclass `StoryConverter`** for different content types
2. **Override `set_content_elements()`** to handle your content structure
3. **Add new `set_*()` methods** for additional ANS fields

**Example: Custom Story Converter Subclass:**
```python
class StoryConverterCustomFormat(StoryConverter):
    """
    Custom converter for stories with a different content structure.
    
    Subclass StoryConverter and override set_content_elements() to handle
    your specific content format.
    """
    
    def set_content_elements(self, story_data=None):
        """
        CUSTOMIZE: Override this method to handle your content structure.
        
        This is the most commonly customized method since content formats
        vary significantly between CMSs.
        """
        # Get your content data
        data = story_data if story_data else self.source_data.get("body", "")
        
        # Process your content format
        # Example: If your CMS provides structured content blocks
        content_elements = []
        for block in data:
            if block["type"] == "paragraph":
                content_elements.append({
                    "type": "text",
                    "content": block["text"]
                })
            elif block["type"] == "heading":
                content_elements.append({
                    "type": "heading1",
                    "content": block["text"]
                })
            # Add more block type handling as needed
        
        self.ans["content_elements"] = content_elements
    
    def set_custom_field(self):
        """
        Add new methods for additional ANS fields your organization needs.
        
        Example: Setting a custom ANS field that's specific to your use case.
        """
        # TODO: Map your CMS field to ANS field
        custom_value = self.source_data.get("your_custom_field", "")
        if custom_value:
            self.ans["your_custom_ans_field"] = custom_value
```

**Registering Custom Converters:**

After creating a custom converter, register it in `adapter_temporal/activities.py`:

```python
# In adapter_temporal/activities.py, add your converter to CONVERTER_CLASSES
CONVERTER_CLASSES = {
    "StoryConverter": StoryConverter,
    "StoryConverterHTMLBody": StoryConverterHTMLBody,
    "StoryConverterRecipeBody": StoryConverterRecipeBody,
    "ImageConverter": ImageConverter,
    "StoryConverterCustomFormat": StoryConverterCustomFormat,  # Add your custom converter
}
```

Then reference it in `adapter/identify.py` when identifying content types.

### 4. Image Converter (`adapter/convert_image.py`)

**File:** `adapter/convert_image.py`  
**Class:** `ImageConverter`

**What to customize:**
- Image URL extraction
- Image metadata mapping (alt text, caption, etc.)
- Image processing logic

### 5. Inventory Database (`adapter/inventory.py`)

**File:** `adapter/inventory.py`  
**Class:** `FakeNewsToArcInventory`

**What to customize:**
- Database schema (if you need additional fields)
- Table name (currently "inventory")
- Field names in `load_inventory()` method
- Database location/path

### 6. Source System References

**Search for:** `"fake-news"` throughout the codebase

**Files to update:**
- `adapter/convert_story.py`: `"system": "fake-news"` → your CMS name
- Any logging messages that reference "fake-news"
- Comments that mention "fake-news"

### 7. Temporal Activities (Optional)

**File:** `adapter_temporal/activities.py`

**What to customize:**
- `call_extract_api()` - Only if using Temporal
- API endpoint in Temporal activity

## Testing Your Customizations

1. **Start with fixtures:** Create test fixtures matching your CMS data structure
2. **Test identify:** Verify content type detection works
3. **Test convert:** Check ANS output matches expectations
4. **Test end-to-end:** Run full workflow with sample data

## Creating Custom Converters

**Most organizations will need to create custom converters.** Almost everyone will need to customize `set_content_elements()` or subclass `StoryConverter` to handle different content structures.

### Why Create Custom Converters?

- **Different content formats:** Your CMS may structure content differently (blocks, rich text, markdown, etc.)
- **Additional ANS fields:** Your organization may need to set ANS fields not covered by the base converter
- **Content type variations:** Different story types may need different processing logic

### Pattern 1: Subclass StoryConverter for Content Elements

**Most common customization:** Override `set_content_elements()` to handle your content structure.

**Example:**
```python
class StoryConverterCustomFormat(StoryConverter):
    """
    Custom converter for stories with structured content blocks.
    
    Almost everyone needs to customize content_elements handling.
    """
    
    def set_content_elements(self, story_data=None):
        """
        CUSTOMIZE: Override to handle your content structure.
        
        This method is the most commonly customized since content formats
        vary significantly between CMSs.
        """
        # Get your content data - adjust field name as needed
        data = story_data if story_data else self.source_data.get("content_blocks", [])
        
        content_elements = []
        
        # Process your structured content
        for block in data:
            if block["type"] == "paragraph":
                content_elements.append({
                    "type": "text",
                    "content": block["text"]
                })
            elif block["type"] == "heading":
                level = block.get("level", 1)
                content_elements.append({
                    "type": f"heading{level}",
                    "content": block["text"]
                })
            elif block["type"] == "list":
                content_elements.append({
                    "type": "list",
                    "list_type": block.get("list_type", "unordered"),
                    "items": block["items"]
                })
            # Add more block types as needed
        
        self.ans["content_elements"] = content_elements
```

### Pattern 2: Add New ANS Field Methods

Add methods to set additional ANS fields your organization needs:

```python
class StoryConverterExtended(StoryConverter):
    """Converter with additional ANS fields."""
    
    def set_custom_metadata(self):
        """Set custom ANS fields specific to your organization."""
        # TODO: Map your CMS fields to ANS fields
        if self.source_data.get("custom_field"):
            self.ans["additional_properties"]["custom_field"] = \
                self.source_data["custom_field"]
    
    def build_ans(self):
        """Override build_ans to include custom methods."""
        super().build_ans()  # Call parent to set standard fields
        self.set_custom_metadata()  # Add your custom fields
        return self.ans
```

### Pattern 3: Register Custom Converters

After creating a custom converter:

1. **Import it in `adapter_temporal/activities.py`:**
```python
from adapter.convert_story import StoryConverterCustomFormat
```

2. **Add to `CONVERTER_CLASSES` dictionary:**
```python
CONVERTER_CLASSES = {
    "StoryConverter": StoryConverter,
    "StoryConverterHTMLBody": StoryConverterHTMLBody,
    "StoryConverterRecipeBody": StoryConverterRecipeBody,
    "ImageConverter": ImageConverter,
    "StoryConverterCustomFormat": StoryConverterCustomFormat,  # Your custom converter
}
```

3. **Reference in `adapter/identify.py` when identifying content:**
```python
# In identify_content_type()
if content.get("custom_format_indicator"):
    content_item.converter_name = ConverterNames.CUSTOM_FORMAT.value
```

4. **Add to `ConverterNames` enum in `adapter/identify.py`:**
```python
class ConverterNames(str, Enum):
    STORY = "StoryConverter"
    HTML_STORY = "StoryConverterHTMLBody"
    RECEPIE = "StoryConverterRecipeBody"
    IMAGE = "ImageConverter"
    CUSTOM_FORMAT = "StoryConverterCustomFormat"  # Add your converter
```

## Common Customization Patterns

### Pattern 1: Different Field Names
If your CMS uses different field names, search and replace:
- `headline` → your headline field
- `publish_date` → your date field
- `section` → your section field

### Pattern 2: Different Content Structure
If your content structure differs:
- **Subclass `StoryConverter`** and override `set_content_elements()`
- Update `identify_content_type()` to detect your structure
- Register your new converter class

### Pattern 3: Additional Content Types
To add new content types:
1. Add to `ContentTypeArcXP` enum in `adapter/identify.py`
2. Add detection logic in `identify_content_type()`
3. Create converter class in `adapter/convert_*.py`
4. Register in `CONVERTER_CLASSES` in `adapter_temporal/activities.py`
5. Add to `ConverterNames` enum in `adapter/identify.py`

## Finding Customization Points

### Method 1: Search for TODO Comments
```bash
grep -r "TODO" adapter/
```

### Method 2: Search for "fake-news" References
```bash
grep -r "fake-news" adapter/
```

### Method 3: Look for `source_data.get()` Calls
These indicate where source data is accessed:
```bash
grep -r "source_data.get" adapter/
```

### Method 4: Review Converter Methods
All `set_*()` methods in converter classes are customization points:
```bash
grep -r "def set_" adapter/convert_*.py
```

## Extending Converters with Additional ANS Fields

**Many organizations need to set additional ANS fields** beyond what the base converters provide. Here's how to add them:

### Adding New ANS Field Methods

1. **Create a new method** in your converter class (or subclass):

```python
class StoryConverterExtended(StoryConverter):
    """Converter with additional ANS fields."""
    
    def set_subtitle(self):
        """Set ANS subtitle field from your CMS data."""
        # TODO: Update field name to match your CMS
        subtitle = self.source_data.get("subtitle", "")
        if subtitle:
            self.ans["subheadlines"] = {"basic": subtitle}
    
    def set_distributor(self):
        """Set distributor information if your content comes from wires."""
        # TODO: Map your distributor field
        if self.source_data.get("wire_source"):
            self.ans["distributor"] = {
                "category": self.source_data["wire_source"],
                "name": self.source_data.get("wire_name", "")
            }
    
    def set_expiration_date(self):
        """Set expiration date if your content has one."""
        # TODO: Map your expiration date field
        exp_date = self.source_data.get("expires_at")
        if exp_date:
            # Format date appropriately
            self.ans["expiration_date"] = exp_date
    
    def build_ans(self):
        """Override build_ans to include all custom methods."""
        # Call parent to set standard fields
        super().build_ans()
        # Add your custom field setters
        self.set_subtitle()
        self.set_distributor()
        self.set_expiration_date()
        return self.ans
```

2. **Reference ANS documentation** to understand field structure:
   - ANS fields: https://arcxp.github.io/ans-schema/
   - Each field has a specific structure that must be followed

3. **Test with sample data** to ensure fields are set correctly

### Common ANS Fields to Consider Adding

- `subheadlines.basic` - Subtitle
- `description.basic` - Story description/abstract
- `taxonomy.tags` - Content tags
- `taxonomy.sections` - Additional sections
- `distributor` - For wire content
- `expiration_date` - Content expiration
- `additional_properties` - Custom metadata
- `workflow` - Publishing workflow status
- `revision` - Content revision information

## Recommended Customization Order

1. **Extract** - Get your data flowing first
2. **Identify** - Ensure content types are detected correctly
3. **Convert (basic)** - Get one content type working end-to-end
4. **Convert (content_elements)** - **CRITICAL** - Customize content_elements handling
5. **Convert (additional fields)** - Add ANS fields your organization needs
6. **Convert (advanced)** - Add remaining content types and edge cases
7. **Polish** - Update naming, logging, error messages

## Getting Help

- Review fixture files in `/fixtures` to understand expected data structures
- Check `adapter/ReadMe.md` for detailed explanations of each component
- Examine test files in `adapter_temporal/tests/` for usage examples

