# Put FeedbackLoop Online

This guide uses **PythonAnywhere's free plan**. It suits a first test with 5 to 10 people because it runs Flask directly and keeps files on disk, which SQLite needs.

**Know the limits** ([plan details](https://help.pythonanywhere.com/pages/FreeAccountsFeatures/), checked December 2026): one web app, one worker, 512 MB of storage, and the app expires after a month, so check the Web tab for its expiry date and how to extend it. If you outgrow it, see [other options](#other-options).

---

## 1. Get the code and add your products

Create an account at [pythonanywhere.com](https://www.pythonanywhere.com/), open a **Bash** console and run:

```bash
git clone https://github.com/majidraza1228/review-user-feedback.git
cd review-user-feedback
mkvirtualenv --python=/usr/bin/python3.13 feedbackloop
pip install -r requirements.txt
flask add-product "Product name" "Category" "One or two sentences about it"
```

Run the last line once for each product you want reviewed. Use your own products. **Don't run `seed.py` here:** its reviews are made up. The hosted site would hide them, but they don't belong in your live database.

## 2. Create the web app

On the **Web** tab, choose **Add a new web app**, then **Manual configuration**, then the same Python version. Set **Virtualenv** to `feedbackloop`.

Open the **WSGI configuration file** linked on that tab and replace everything in it with this. Use your own username and a long, new password.

```python
import os
import sys

os.environ["ADMIN_PASSWORD"] = "choose-a-long-password"
os.environ["CLIENT_IP_HEADER"] = "X-Real-IP"

sys.path.insert(0, "/home/YOUR_USERNAME/review-user-feedback")

from wsgi_app import application
```

This file stays on PythonAnywhere, so the password never goes into GitHub.

`CLIENT_IP_HEADER` matters. [Every visitor arrives through PythonAnywhere's load balancer](https://help.pythonanywhere.com/pages/WebAppClientIPAddresses/), so without it all your users would share one review limit.

Turn on **Force HTTPS** on the Web tab so the admin password is encrypted, then click **Reload**.

## 3. Check it before you share it

- [ ] The home page shows your products and no sample ones
- [ ] `/admin` asks for a password. The username can be anything
- [ ] A review you send appears on the product page and in `/admin`
- [ ] The site works on your phone

Delete your test review afterwards with `flask delete-review NUMBER`. The admin page shows the number.

Then finish [`product-os/launches/checklist.md`](../product-os/launches/checklist.md).

---

## Looking after it

Run these in a Bash console, after `workon feedbackloop` and `cd ~/review-user-feedback`.

| To | Run |
|---|---|
| Add a product | `flask add-product "Name" "Category" "Description"` |
| Remove a product that has no reviews | `flask remove-product NUMBER` |
| Delete a review (spam, or its author asked) | `flask delete-review NUMBER` |
| Back up the data | `flask backup ~/backup-2026-12-31.db` |
| Get the latest code | `flask backup ~/before-update.db`, then `git pull`, then **Reload** on the Web tab |

**To undo an update:** run `git log --oneline` to find the previous version, `git checkout` that version, then **Reload**.

**To restore a backup:** copy the backup over `database.db`, then **Reload**. Reviews sent after the backup are lost.

Download a backup to your own computer each week from the **Files** tab. Errors are in the **error log** linked on the Web tab.

---

## Other options

| Option | Rough cost | Choose it when |
|---|---|---|
| PythonAnywhere free | $0 | You're testing with a small group |
| PythonAnywhere Developer | [$10 a month](https://blog.pythonanywhere.com/222/) | You want to keep it running without changing anything |
| Fly.io with a small disk | [About $3 to $4 a month](https://bex.co/blog/2026/10/14/railway-vs-render-vs-flyio-solo-developer-hidden-costs) | You're comfortable with command-line tools |

On any other host, serve `wsgi_app:application`, set `ADMIN_PASSWORD`, set `CLIENT_IP_HEADER` to that host's header for the visitor's address, and set `DATABASE_PATH` to a file on a disk that survives restarts.
