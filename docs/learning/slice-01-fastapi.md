# Slice 1 — FastAPI briefing page

## What I built
<!-- 2-3 lines: which files, what the page shows at / -->
Two sets of files are built..the python scripts app.py and queries.py that retrieve and process data and the Jinja templates that produce the html using the retrieved data

## Concepts

### Routes and the server
<!-- What does @app.get("/") do? What is uvicorn's job vs FastAPI's?
     Why does `python -m aimobility_news.web` run __main__.py? -->
These relate to different layers of your AIMobility News web application: request routing, web serving and application startup.

@app.get("/") is a Python decorator that registers the function immediately below it with FastAPI. When one enters http://localhost:8000/ on the web browser, the browser sends an HTTP GET request. FastAPI looks up its registered routes, finds the corresponding function and executes it.

FastAPI defines what your web application does. Uvicorn makes it accessible over the network.

Python automatically looks for __main__.py whenever you execute a package using -m.

### Jinja2 templates
<!-- How do extends / block / include fit together (base.html,
     briefing.html, _item.html)? How does data get from home_page into
     the template (the dict in TemplateResponse)? What is a filter
     (local_time)? -->
Jinja2 is responsible for turning Python data into HTML that the browser can display.
Rather than generating HTML directly in Python, I had defined HTML templates containing placeholders, loops, conditional statements and reusable components. Jinja2 fills these in using the data supplied by your FastAPI functions.

The extends directive inherits a common layout (base.html), block defines or overrides sections of that layout (briefing.html), and include inserts reusable template components (_item.html). 

FastAPI's TemplateResponse() passes a dictionary of data (known as the template context) from home_page() to Jinja2, where the dictionary keys become accessible variables. 

Filters such as local_time are functions that transform or format values for display without modifying the underlying data.


### Joining two sources by URL (aidb_items)
<!-- Why the join happens in Python, what by_url holds, why .get() and
     not [] -->

Join has to happen in Python as the story_texts of AIDB are stored in JSON.  the story URLs have to be rebuilt in Python by story_urls() before they match.

by_url is the lookup table before the join.  

.get() is used to avoid an exception when  a row's URL isn't in by_URL



### HTML pieces
<!-- <details>/<summary>, and why a class name doesn't change behaviour -->
The HTML <details> element creates an expandable and collapsible section, while <summary> defines the visible heading that users click to toggle it.

A class name is simply a label that allows CSS to style an element or JavaScript to identify and manipulate it. A class name by itself does not change the appearance or behaviour of an HTML element.


## Pitfalls I hit
<!-- Pick the ones that taught you most, e.g.: elif vs elseif; the stray
     {% endblock %}; loop not passed to {% include %}; missing endfor;
     </ul> inside the loop (4 vs 24); <details">; ep.items vs ep["items"];
     seen = [], set() being a tuple -->

In Jinja, I learnt to: 1) use double {} to output values into HTML, 2) use proper syntax for conditional and loop statements

I also learnt about python programming that set() is a collection of unique values with no order. 

These learnings are derived from mistakes made in the programming. 

## How I'd explain it to someone else
<!-- The request → route → queries → reshape → template → HTML flow,
     in a few sentences -->
when user opens the browser to localhost URL and port 8000, the brower sends a GET HTTP request to Uvicorn, which passes it to FastAPI.  FastAPImatches the URL to the appropriate route and executes the corresponding python decorator function.  This could involve queriying the SQLite database and reshaping the retrieved data suitable for presentation.  The function then passes the data to Jinja2 through TemplateResponse(), where templates, reusable components and filters are used to generate HTML.  The resulting htML is sent back through uvicorn to the browser, which renders the webpage.