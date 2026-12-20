"""Garmin Connect MCP server for Claude Desktop.

The server is split into small modules:

    app.py            shared FastMCP instance, logging, .env loading
    auth.py           sign-in (token cache, personal API key, cached client)
    login.py          browser login page, garmin_login and garmin_status
    helpers.py        helpers shared by all tools (_safe, dates, formatting)
    tools/            the Garmin data tools, grouped by topic
    prompts.py        ready-made prompts
    personal_api.py   client for Garmin's personal API key
    __main__.py       entry point (`python -m garmin_connect_mcp [login]`)
"""
