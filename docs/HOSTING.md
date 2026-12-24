# Put FeedbackLoop Online for Free

Neither option below costs anything or asks for a card. Prices and limits were checked on 24 December 2026, so look at the linked pages before you start.

| | A. Railway | B. Your own computer |
|---|---|---|
| **Good for** | A test over days or weeks | Showing someone today |
| **Account** | Railway, using GitHub | None |
| **Card** | No | No |
| **Goes offline** | Sleeps when nobody is using it, and wakes on the next visit | When you stop it or your computer sleeps |
| **Expires** | The 30-day trial does. You then switch to the free plan (see [below](#when-the-30-day-trial-ends)) | The link changes every time you start it |
| **Reviews are kept** | Yes, on a volume. The app won't start without one | Yes, in a file on your computer |

**Start with Railway** if you want 5 to 10 people to use it in their own time.

---

## A. Railway

### 1. Create the project

1. Sign up at [railway.com](https://railway.com) with GitHub. Don't add a card.
2. Create a new project, choose **Deploy from GitHub repo**, and pick `review-user-feedback`.

The first deploy fails with "FeedbackLoop did not start". That's expected: the app refuses to run until it has somewhere safe to keep reviews.

### 2. Add a volume, so reviews are kept

Right-click the project canvas, create a **volume**, connect it to the service, and set the mount path to exactly:

```
/data
```

### 3. Set two variables

In the service's **Variables** tab:

| Name | Value |
|---|---|
| `ADMIN_PASSWORD` | A long, new password. Don't share it or put it in GitHub |
| `CLIENT_IP_HEADER` | `X-Real-IP` |

Without the second one, all your visitors could end up sharing one review limit. [Railway fills in this header](https://docs.railway.com/networking/public-networking/specs-and-limits) with each visitor's address.

Deploy the changes. The logs should say `Listening at`.

### 4. Get your link

In the service's **Settings**, under **Networking**, choose **Generate Domain**.

### 5. Add your products

The site starts empty. Install [Railway's command-line tool](https://docs.railway.com/cli) and connect to the running app:

```bash
npm i -g @railway/cli
railway login
railway link        # choose the project and service
railway ssh         # the first time, it asks to register an SSH key
```

You're now inside the running app. Add each product people should review, then leave:

```bash
feedbackloop add-product "Product name" "Category" "One or two sentences about it"
exit
```

If `railway ssh` can't connect, open the site in your browser first to wake it.

### 6. Check it before you share it

- [ ] The home page shows your products and no sample ones
- [ ] `/admin` asks for a password. The username can be anything
- [ ] A review you send appears on the product page and in `/admin`
- [ ] After you choose **Redeploy**, that review is still there
- [ ] The site works on your phone

Delete your test review with `feedbackloop delete-review NUMBER` inside `railway ssh`. The admin page shows the number. Then finish the [launch checklist](../product-os/launches/checklist.md).

---

## Make sure you're never charged

- **Don't add a card, and don't upgrade to Hobby.** Hobby costs $5 a month.
- Both the trial and the free plan [work without a card](https://docs.railway.com/pricing/free-plan). When their credit runs out, the app stops.
- The free plan includes $5 of use a month. This app used about 60 MB of memory in testing, which is well under that at [Railway's prices](https://docs.railway.com/pricing/plans).
- Railway's **Usage** page shows how much you've used.

## When the 30-day trial ends

New accounts start on a trial with a one-time $5 credit. It [ends after 30 days, or sooner if the credit runs out](https://docs.railway.com/pricing/free-trial), and **the site stops**.

1. **Before day 30, [download a backup](#back-up-your-reviews).** Put a reminder in your calendar.
2. When the trial ends, open Railway's **Plans** page and choose **Free**, not Hobby.
3. Redeploy the app, then check that your reviews are there.

**Don't leave it too long.** Railway deletes a trial account's volume, including your reviews, 30 days after the trial's credit expires.

After that, on the free plan:

- The site sleeps after 5 to 10 quiet minutes. The next visitor waits a little while it wakes.
- If you use more than $5 in a month, it stops until the next month. Your reviews are kept.
- You get one project with one volume of 0.5 GB, which is plenty for text reviews.

---

## Back up your reviews

Do this every week, and before you update the app. Inside `railway ssh`:

```bash
feedbackloop backup /data/backup-2026-12-31.db
exit
```

Then, on your own computer:

```bash
railway volume files download /backup-2026-12-31.db
```

**To restore it:** upload it over the live database, then choose **Redeploy**. Reviews sent after the backup are lost.

```bash
railway volume files upload backup-2026-12-31.db /database.db --overwrite
```

**To undo an update:** open the service's **Deployments**, find the last version that worked, and redeploy it. If it's no longer available, revert the change on GitHub instead.

## Other admin commands

Run these inside `railway ssh`:

| To | Run |
|---|---|
| Delete a review (spam, or its author asked) | `feedbackloop delete-review NUMBER` |
| Remove a product that has no reviews | `feedbackloop remove-product NUMBER` |

---

## B. Your own computer

This gives you a temporary public link using a [Cloudflare quick tunnel](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/). It needs no account, and works only while both commands below are running.

Install [`cloudflared`](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/), then on macOS or Linux:

```bash
cd review-user-feedback
pip install -r requirements.txt
export DATABASE_PATH="$PWD/live.db"      # keeps real reviews apart from your sample data
export CLIENT_IP_HEADER="CF-Connecting-IP"
export ADMIN_PASSWORD="choose-a-long-password"

flask add-product "Product name" "Category" "One or two sentences about it"
gunicorn --bind 127.0.0.1:8000 wsgi_app:application
```

In a second terminal:

```bash
cloudflared tunnel --url http://127.0.0.1:8000
```

Share the link it prints. Press Ctrl+C in both terminals to take it offline.

**Never share `python app.py` this way.** It runs in debug mode, which can let a visitor run code on your computer and leaves the admin page open.

---

## If you decide to pay later

You don't need this for a first test.

| Option | Cost | What you'd gain |
|---|---|---|
| [Railway Hobby](https://docs.railway.com/pricing/plans) | $5 a month, including $5 of use | More room, your own web address, and a choice of whether it sleeps |
| [Render](https://render.com/pricing) | About $7.25 a month with a 1 GB disk | A site that doesn't sleep |

Avoid [Render's free plan](https://render.com/docs/free) for this app: it can't keep files, so every restart would erase your reviews.

On any other host, use the `Dockerfile`, attach a disk that is kept at `/data`, and set the two variables from step 3. Check that host's docs for the header that holds the visitor's address.
