# Pre-Work: CONTENT MAPPING OF SOURCE DATA TO ANS FIELDS

# Start the fake-news server

The fake-news server runs as a FastAPI service out of the `/fake-news` directory.  

After installing the project requirements, open a terminal, fastapi dev fake-news/main.py and start Fast Api.  Leave this terminal running to keep the Rest API serving fake-news source content at `http://127.0.0.1:8000/`

```fastapi dev fake-news/main.py```

![](../documentation/fake-news-fastapi-screenshot.jpg)

# EXTRACT
- request payload from source cms (fake news)
- begin individual processing of payload
- APPEND - extract from supplementary source and append to initial data so complete transformation can occur

I created a fake CMS's output to stand in for the data you would get from your actual target CMS.  

You need to understand the data characteristics of your target CMS's data export.  You need to know where to find the parts that become important elements in Arc XP, like the article headline, the image source url, the section in which an article is published, the url that an article was published with. 



# IDENTIFY
- what kind of Arc object will this be, which transformation does it need, generate ANS ID
(depending on identify results) 

Your extract payload may give you commingled objects that would need to be treated very differently in the transformation stage, for instance if your extract could have one item be an article followed by another item that is an image.  Or, perhaps your extract will only return articles to you, but their formats are so different that they require different converters so you need to test for the existence of particular fields first and then use that test to pick the correct converter to apply.

It is a best practice to generate the ans id early in the process so that it can be attached to the object the entirety of its path through the ETL system. You may want to save the ans id and a selection of other identifying data from the source cms to an external inventory database. Then, you can use the inventory to run status queries and determine the health and success of your migrated data. 


# INVENTORY 
- log in db to generate tracking record for future scripts

Elements you may want to include in your inventory database include:
- ans id
- source's identifier
- source's original url
- source's arc xp content type or source's content type


# TRANSFORM 
- reformat and process source data into ANS, could involve several transformations before final result is achieved
- as a result of the pre-work mapping fake-news source content to ans fields, we developed four converters to be appropriately applied during the tranform steps
  
  - a story converter for the majority of fake-news story content
  - a story converter for a subset of fake-news content that comes through with HTML markup instead of as an array of plain strings
  - a story converter for a subset of fake-news content that are recipes
  - an image converter for use when an image is included in fake-news story content

### base_ans

ANS fields are set that are required for a published story or published image by default, even if they are set to empty.  Fields that need to have values set from the fake-news content will be set by specific methods targeted to them.

- `ANS._id` - The unique identifier required of all ANS content.  The identifier is created by combining the fake-news content identifier with the fake-news organization id and then turning this into a Base32 encoded hash that will be a 26-character string i.e. ABC123DEFGHJKMNOP456789RST
- `ANS.version` - The most recent Arc xp version number, e.g. 0.10.11
- `ANS.type` - `story` or `image`.  Other values that are not represented in the fake-news content include `video`, `gallery`, `author`, `redirect`.
- `ANS.source.system` - The name of the original CMS, e.g. `fake-news`
- `ANS.source.source_id` - The source system's identifier for the content that was transformed into this ANS
- `ANS.owner.id` - The Arc XP organization id

Unique ANS fields for a story:
- `ANS.content_elements` - The body of the story
- `ANS.headlines.basic` - The headline of the story

Unique ANS fields for an image:
- `ANS.additional_properties.originalUrl` - The image url from the source cms.  Must be publicly accessible or the image won't be imported into Arc XP.
- `ANS.additional_properties.originalName` - The image's name. 
- `ANS.additional_properties.published` - The flag that will cause the image to be published when it is loaded into Arc XP.

### set_alt_text

Images set an optional alt text property (`ANS.alt-text`)

### set_caption

Images set an optional caption property (`ANS.caption`)

### set_content_elements

Story paragraphs are recorded in the content elements array (`ANS.content_elements`). Images do not use the content elements array.

The story converter uses a library that includes parsers to turn HTML content into the different kinds of content elements: plain text, lists, headings, etc.  The library is meant for HTML content, but can also be adapted for use with straight text.  The story converter shows very basic use of the HTML2ANS library in both situations.  A developer can import the HTML2ANS library and add custom subclasses to the adapter to examine and replace elements of source content with customized ANS.

### set_credits

Author information (`ANS.credits.by`) is optional in Arc XP stories, and is found in the fake-news story content. ANS allows for other optional author fields (`ANS.credits.*`) that are not represented in the fake-news converter.

Author information is optional in Arc XP images, and is not found in the fake-news image content, so the fake-news image converter does not contain a credits stub method.

### set_description

Description (`ANS.description.basic: str`) is an optional field for story content, and may be left out of the final ANS transformation.  Fake-news recipe source content contains a description, but the other story sources do not.

Description does not apply to image content.

### set_distributor

A distributor property (`ANS.distributor.*``) attaches a restriction to an Arc XP content such that it can only be used on a specfic website in the Arc XP organization, and if the content is an image, the distributor enables a filter that can be used in the photo Center UI.

Distributors on stories are most often used when the story comes from an external source delivered to the organization as an inbound wire, and so in the fake-news coverter the distributor property is not included in the story ANS. 

The fake-news image converter includes a method to demonstrate setting the property.

### set_expiration_date

Images can have an expiration date (`ANS.additional_properties.expiration_date`) which is most usually applied when the image comes into Arc XP from an external inbound wires source and the contract the organization has with the external source requires that after a certain timeframe the image must no longer be used. This field is the flag that allows a Photo Center process to clean up images that are not used inside of other Arc XP content.

Expiration date does not apply to stories.  The fake-news image converter includes a method to demonstrate setting the property.

### set_headline

Headline (`ANS.headlines.basic: str`) is a required for publish field for story content.  You must locate the headline field in your system's source content, or construct a headline out of several source content fields if necessary.

Headline does not apply to image content.

### set_original_name

Images set an optional but recommended property that associates a "file name" to the image after it is imported into Arc XP (`ANS.additional_properties.originalName`)

### set_promo_item

The story converter will set ANS fields to record a featured media item (`ANS.promo_items.*`).  Featured media does not apply to images.

When an image is used as a featured media, the image has to be converted to ANS and that image ANS has to be sent to Arc XP. In the story where it is used ANS.promo_items contains a reference to the ANS id that the image will have in Arc XP. 

The actual conversion of the featured media image into Arc XP image ANS has to happen in a seperate process after the story conversion, where the fake-news image source content is sent to the adapter and converted by the image converter. This adapter demonstrates creating a stand-in for the image's source content as part of the story conversion that contains the information necessary to allow the image converter to operate.

### set_publish

The story converter will set two ANS fields 
- `ANS.publish_date: date` 
- `ANS.display_date: date`

when fake-news contains a publish date. 

The converter also sets a field in the Migration Center payload 
- `MC.arcAdditionalProperties.story.publish: True`

that will cause the story ANS to be published as part of the load process sending the ANS into Arc XP.

The image converter sets the images as published by default without setting a specific publish date to the image ANS, instead letting the date be set automatically by Arc XP when the image ANS is accepted into Arc XP. 

Another way to handle fake-news image dates could have been to carry the publish date from the story where the image url was used into the image source data, and then write the image converter to use a method that set the image's publish date and display date in the same way as the story's dates.

### set_section

Sections (`ANS.websites.website_primary_section`, `ANS.websites.website_sections`) are required to publish an Arc XP story.

Sections are not applied to Arc XP images.

### set_subheadline

Subheadline (`ANS.subheadlines.basic: str`) is an optional field for story content, and may be left out of the final ANS transformation.  Fake-news source content does not contain a subheadline component.

Subheadline does not apply to image content.

### set_subtitle

Images set an optional subtitle property (`ANS.subtitle`)

### set_subtype

Subtype (`ANS.subtype`) is an optional ANS field that the fake-news process does not make use of.  Subtype often has applications for use with story ANS.  

Subtype is not applicable for image ANS.

### set_taxonomy_tags

Tags (`ANS.taxonomy.tags`) are optional in Arc XP stories.  Fake-news story content does not contain tags.

Tags are not applied to Arc XP images.

### set_unpublished

The image converter brings in fake-news images published by default.  This method shows how you would reverse this to bring an image in unpublished instead. 

Images are published when the ANS is sent into Arc XP with `ANS.additional_properties.published: true` 

# LOAD 
- send ANS payload to Arc XP via Migration Center API
