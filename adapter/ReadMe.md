# Standalone Adapter

## Note: Non-Orchestrated Execution

This standalone adapter is **not orchestrated**, meaning you must run each script independently and manually update code to pass data between steps. Each stage (extract, identify, transform, load) must be executed separately, and you need to modify the code to access the correct source content for each step.

### When to Use the Standalone Adapter

The standalone adapter is ideal for:
- **Iterative development**: Modify and test transformation logic in small pieces
- **Debugging**: Step through each stage individually to identify issues
- **Learning**: Understand how each component works in isolation
- **Customization**: Test converter modifications before integrating into the full pipeline

For **orchestrated execution** that automatically passes data from function to function and moves through states until completion, see the [Temporal adapter](../adapter_temporal/ReadMe.md).

---

## Setup

Before running any scripts, ensure you have created and activated a virtual environment and installed the project dependencies (see the main [README.md](../README.md) Quick Start section).

---

## Pre-Work: Content Mapping of Source Data to ANS Fields

Before you begin coding, you need to **map your source CMS data structure to Arc XP ANS format**. This mapping exercise helps you understand:

- Which source fields correspond to which ANS fields
- What data transformations are needed (date formats, URL structures, etc.)
- Which fields are required vs. optional
- How to handle different content types (stories, images, recipes, etc.)

### How to Create Your Mapping

1. **Examine your source CMS data export**
   - Get sample JSON/XML exports from your CMS
   - Identify all available fields and their data types
   - Note field names, nested structures, and data formats

2. **Review Arc XP ANS schema**
   - Reference: https://arcxp.github.io/ans-schema/
   - Understand required vs. optional fields
   - Identify ANS field structures and data types

3. **Create a mapping document**
   - List each ANS field you need to populate
   - Document which source field(s) provide the data
   - Note any transformations needed (formatting, parsing, combining fields)
   - Identify fields that don't have a direct source (may need defaults or be skipped)

### Example Story Mapping (fake-news → ANS)

**Not an exhaustive mapping of fields** that an organization might migrate but with these ANS fields you will create a minimally viable and usable Arc XP story document.

| ANS Field | Source Field | Transformation Notes |
|-----------|--------------|---------------------|
| `ANS.headlines.basic` | `headline` | Direct mapping |
| `ANS.content_elements` | `many_lines_of_content` | Array of strings, may contain image URLs |
| `ANS.publish_date` | `publish_date` | Reformat from ISO to `YYYY-MM-DDTHH:mm:ss.SSSZ` |
| `ANS.source.source_id` | `extra_properties.identifier` | UUID from nested object |
| `ANS.credits.by[0].name` | `author` | Parse "Name, Organization" format |
| `ANS.websites.website_primary_section` | `section` | Convert to section reference format |
| `ANS.canonical_url` | `url` | Extract path, remove query parameters |
| `ANS.promo_items.basic.url` | `hero` | Image URL, requires separate image conversion |

### Required Fields for Stories
- `ANS.headlines.basic` - Must have a headline
- `ANS.content_elements` - Story body content
- `ANS.websites.website_primary_section` - Section reference (required for publishing)
- `ANS._id` - Unique identifier (generated from source identifier + org)

### Required Fields for Images
- `ANS.additional_properties.originalUrl` - Publicly accessible image URL
- `ANS._id` - Unique identifier (generated from image URL + org)

### Common Transformations Needed
- **Dates**: Your CMS date format → Arc XP format (`YYYY-MM-DDTHH:mm:ss.SSSZ`)
- **URLs**: Full URLs → Path-only format for canonical URLs (not for images)
- **Sections**: Section names → Section reference objects with `/section-name` format (not for images)
- **Content**: Plain text/HTML → ANS content_elements array (only for stories)
- **Authors**: Various formats → ANS credits structure

The fake-news service (`/fake-news`) provides a complete example mapping. Review:
- `fake-news/fake_content.py` - Source data structure
- `adapter/convert_story.py` - Mapping implementation (see `set_*()` methods)
- `adapter/identify.py` - Content type identification logic
- `adapter/convert_image.py` - Image mapping implementation

### Image Mapping During Story Transformation

Images in fake-news are **captured during story transformation**, not as separate content items. This is a common pattern where images are embedded within story content:

1. **Images in Story Content** (`many_lines_of_content`):
   - During `set_content_elements()`, the converter processes each content line
   - If a line contains an HTTP image URL (detected by `is_http_image_url()`), it:
     - Creates an image reference in `content_elements` (not the image ANS itself)
     - Adds the image URL to `images_to_convert` list for later conversion
     - Generates the image ANS ID from the URL + org

2. **Hero/Featured Images** (`hero` field):
   - During `set_promo_item()`, the `hero` field is checked
   - If it's an image URL, it becomes `ANS.promo_items.basic`
   - The image URL is also added to `images_to_convert` list

3. **Separate Image Conversion**:
   - Images in `images_to_convert` are converted separately using `ImageConverter`
   - Each image gets its own ANS object with `ANS._id` generated from URL + org
   - The story references these images using their ANS IDs


## Environment Variables

The standalone adapter uses environment variables for configuration. Create a `.env` file in the repository root with the following variables:

- **`ORG`** - Your Arc XP organization ID (default: `"cetest"`)
- **`ENV`** - Arc XP environment: `"sandbox"` or `"production"` (default: `"sandbox"`)
- **`WEBSITE`** - Your Arc XP website ID (default: `"cetest"`)
- **`BEARER_TOKEN`** - Arc XP API bearer token (required for loading content)

All `__main__` sections in the adapter files use these environment variables. You can override defaults by setting them in your `.env` file.

Example `.env`:
```
ORG=your-org-id
ENV=sandbox
WEBSITE=your-website-id
BEARER_TOKEN=your-bearer-token
```

## Next Steps

After completing your mapping:
1. Set up your `.env` file with the required environment variables
2. Update `adapter/extract.py` to connect to your CMS
3. Modify `adapter/identify.py` to recognize your content types
4. Customize converters in `adapter/convert_story.py` and `adapter/convert_image.py`
5. Test each transformation step individually using the standalone adapter

See `CUSTOMIZATION_GUIDE.md` for detailed customization instructions.

---


## ETL Pipeline Stages

The standalone adapter implements four main stages of the ETL pipeline. Each stage can be run independently, allowing you to test and debug incrementally.

### EXTRACT

**Purpose**: Retrieve content from your source CMS

**Implementation**: `adapter/extract.py`

The extract stage requests payload data from your CMS source. The fake-news service (`/fake-news`) provides a mock CMS that simulates this behavior.

**Key Considerations**:
- Understand your CMS's data export format (JSON, XML, etc.)
- Identify where critical fields are located (headlines, URLs, sections, images)
- Handle authentication if required
- Consider pagination if your CMS returns large datasets

**Note**: The current implementation does not include supplementary data extraction (e.g., fetching additional metadata from other endpoints). You may need to extend `extract.py` to append data from multiple sources if your transformation requires information beyond what a single API call provides. 



### IDENTIFY

**Purpose**: Determine content type, select appropriate converter, and generate Arc XP ANS IDs

**Implementation**: `adapter/identify.py`

The identify stage processes each item from the extract to:
- Determine the Arc XP content type (story, image, etc.)
- Select the appropriate converter class for transformation
- Generate a unique ANS ID early in the process

**Key Considerations**:
- Your extract may contain **commingled objects** (articles mixed with images, videos, etc.) that require different transformation logic
- Even if all items are stories, they may have **different formats** requiring different converters (e.g., HTML content vs. plain text, recipes vs. standard articles)
- **Generate ANS IDs early** so they can be tracked throughout the ETL pipeline
- Use field existence checks to determine content type (e.g., presence of `headline` + `url` indicates a story)

**Best Practice**: Save the ANS ID and identifying metadata to an inventory database at this stage. This allows you to track the health and success of your migration and query status at any point. 


### INVENTORY

**Purpose**: Track processed items and their status through the ETL pipeline

**Implementation**: `adapter/inventory.py`

The inventory system maintains a SQLite database that records each processed item's journey through the pipeline.

**Recommended Inventory Fields**:
- `ans_id` - The Arc XP identifier
- `source_identifier` - Your CMS's unique identifier for the item
- `source_url` - Original URL from your CMS
- `content_type` - Arc XP content type (story, image, etc.)
- `converter_function` - Which converter was used
- `status_note` - Current status (inventoried, transformed, submitted_to_migration_center, etc.)
- `env` - Environment (sandbox/production)

**Usage**: Query the inventory database to:
- Track migration progress
- Identify failed items
- Generate status reports
- Resume interrupted migrations


### TRANSFORM

**Purpose**: Convert source CMS content into Arc XP ANS (Arc Native Specification) format

**Implementation**: `adapter/convert_story.py`, `adapter/convert_image.py`

The transform stage applies the appropriate converter to reformat and process source data into ANS format. Based on the fake-news content mapping, this starter kit includes four converters:

1. **StoryConverter** - Standard story content (plain text arrays)
2. **StoryConverterHTMLBody** - Stories with HTML markup
3. **StoryConverterRecipeBody** - Recipe content with structured data
4. **ImageConverter** - Standalone images and images embedded in stories

**Customization**: Every organization will need to customize `set_content_elements()` or create converter subclasses. See the [Customization Guide](../CUSTOMIZATION_GUIDE.md) for detailed patterns.

## ANS Field Reference

Converters build ANS objects by setting required and optional fields. The following sections document the key ANS fields and the converter methods that set them.

### Base ANS Structure

All ANS objects (stories and images) include these base fields, set by default even if empty:

- **`ANS._id`** - Unique identifier (26-character Base32 hash generated from source identifier + organization ID)
- **`ANS.version`** - Most current stable Arc XP version number (e.g., `0.10.11`)
- **`ANS.type`** - Content type (`story`, `image`, `video`, `gallery`, `author`)
- **`ANS.source.system`** - Name of the original CMS (e.g., `fake-news`)
- **`ANS.source.source_id`** - Source system's unique identifier for this content
- **`ANS.owner.id`** - Arc XP organization ID

### Story-Specific Fields

- **`ANS.headlines.basic`** - Story headline (required for publishing)
- **`ANS.content_elements`** - Array containing the story body (text, headings, lists, images, etc.)
- **`ANS.promo_items`** - Story's featured media
- **`ANS.canonical_website`** - Story's primary website
- **`ANS.websites`** - Story's circulation details (section, website, url)

### Image-Specific Fields

- **`ANS.additional_properties.originalUrl`** - Image URL from source CMS (must be publicly accessible)
- **`ANS.additional_properties.originalName`** - Image filename
- **`ANS.additional_properties.published`** - Boolean flag to publish image on import

## Converter Methods Reference

Converters use `set_*()` methods to populate ANS fields. The following methods are available in the template converters. Most organizations will need to customize these methods or add new ones.

> **Note**: In the method descriptions below, `ANS.` refers to a field in the object's ANS, while `MC.` refers to a field in the Migration Center API payload.

### Story Converter Methods

#### `set_headline()`
**ANS Field**: `ANS.headlines.basic`  
**Required**: Yes (for publishing a story)  
**Description**: Sets the story headline. You may need to construct this from multiple source fields (e.g., category + title).

#### `set_content_elements()`
**ANS Field**: `ANS.content_elements`  
**Required**: Yes  
**Description**: **Most commonly customized method.** Processes story body content into ANS content elements array. The starter kit uses the HTML2ANS library to convert HTML or plain text into structured content elements (text, headings, lists, etc.). You can extend HTML2ANS with custom subclasses for specialized content processing. You can also write bespoke methods to transform the source cms body.

#### `set_credits()`
**ANS Field**: `ANS.credits.by`  
**Required**: No  
**Description**: Sets author information. ANS supports additional optional author fields (`ANS.credits.*`) beyond what the starter kit implements.

#### `set_publish()`
**ANS Fields**: `ANS.publish_date`, `ANS.display_date`, `MC.arcAdditionalProperties.story.publish`  
**Required**: No  
**Description**: Sets publication dates and the Migration Center publish flag. Dates are reformatted from your CMS format to Arc XP format (`YYYY-MM-DDTHH:mm:ss.SSSZ`).

#### `set_section()`
**ANS Fields**: `ANS.websites.website_primary_section`, `ANS.websites.website_sections`  
**Required**: Yes (for publishing)  
**Description**: Sets section references. You may need to map your CMS section names to Arc XP section names, especially if restructuring your section hierarchy.

#### `set_canonical_url()`
**ANS Field**: `ANS.canonical_url` (via circulation)  
**Required**: No  
**Description**: Sets the canonical URL. Full URLs are converted to path-only format (query parameters removed).

#### `set_promo_item()`
**ANS Field**: `ANS.promo_items.basic`  
**Required**: No  
**Description**: Sets featured media (hero image). When an image is used as featured media, it must be converted separately and referenced by its ANS ID. The starter kit demonstrates creating image source data stand-ins during story conversion.

#### `set_description()`
**ANS Field**: `ANS.description.basic`  
**Required**: No  
**Description**: Sets story description/abstract. Used in recipe content but not standard stories in the starter kit.

#### `set_subheadline()`
**ANS Field**: `ANS.subheadlines.basic`  
**Required**: No  
**Description**: Sets subheadline. Not used in fake-news content.

#### `set_subtype()`
**ANS Field**: `ANS.subtype`  
**Required**: No  
**Description**: Sets optional subtype field. Not used in the starter kit.

#### `set_taxonomy_tags()`
**ANS Field**: `ANS.taxonomy.tags`  
**Required**: No  
**Description**: Sets content tags. Not used in fake-news content.

### Image Converter Methods

#### `set_original_name()`
**ANS Field**: `ANS.additional_properties.originalName`  
**Required**: No (but recommended)  
**Description**: Sets the image filename.

#### `set_caption()`
**ANS Field**: `ANS.caption`  
**Required**: No  
**Description**: Sets image caption text.

#### `set_alt_text()`
**ANS Field**: `ANS.alt_text`  
**Required**: No  
**Description**: Sets image alt text for accessibility.

#### `set_subtitle()`
**ANS Field**: `ANS.subtitle`  
**Required**: No  
**Description**: Sets image subtitle.

#### `set_distributor()`
**ANS Field**: `ANS.distributor.*`  
**Required**: No  
**Description**: Attaches usage restrictions (e.g., specific website only). For images, enables Photo Center UI filtering. Commonly used for wire content.

#### `set_expiration_date()`
**ANS Field**: `ANS.additional_properties.expiration_date`  
**Required**: No  
**Description**: Sets image expiration date. Used for wire content with contractual usage timeframes. Enables Photo Center cleanup processes.

#### `set_unpublished()`
**ANS Field**: `ANS.additional_properties.published`  
**Required**: No  
**Description**: Sets image to unpublished state. Template sets images as published by default. 

### LOAD

**Purpose**: Submit transformed ANS content to Arc XP via the Migration Center API

**Implementation**: `adapter/load.py`

The load stage sends the complete Migration Center payload (ANS + circulations + metadata) to Arc XP. The starter kit includes:

- **Single item loading** - `migration_center_to_arcxp()` for individual content items
- **Bulk loading** - `migration_center_to_arcxp_bulk()` for multiple items (handles 50-item API limit by chunking)

**Migration Center Payload Structure**:
- `ANS` - The transformed Arc XP content object
- `circulations` - Section references, URLs, and website assignments
- `arcAdditionalProperties` - Publishing flags and metadata

**Key Considerations**:
- Bulk API has a 50-item limit per request
- Images should be submitted before stories that reference them
- Authentication requires a valid Arc XP bearer token
- Payloads are validated by Arc XP before acceptance

**Note**: In the Temporal adapter, the load stage is orchestrated automatically. In the standalone adapter, you must call the load function manually after transformation.
