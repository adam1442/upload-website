# Uploading a file (for AI agents)
The token is given to you as `GH_TOKEN`. Never write it into any file.

    curl -sO https://raw.githubusercontent.com/adam1442/upload-website/main/upload.py
    GH_TOKEN=<token> python3 upload.py output.zip

Send the printed link back to the user. Max 50 MB. Uploaded files are public.
