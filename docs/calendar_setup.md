# Google Calendar Setup

This connects the planner to a Google Calendar so it can read exam dates and
add study sessions. It takes about 20-30 minutes, once.

> **Use a test Google account**, not your personal one. The app will be able to
> read and add events in that account's calendar.

## 1. Create a Google Cloud project

1. Go to <https://console.cloud.google.com> and sign in with the test account.
2. At the top, click the project picker, then **New project**.
3. Name it `smart-study-planner` and click **Create**. Make sure it is selected.

## 2. Turn on the Google Calendar API

1. In the menu, go to **APIs & Services > Library**.
2. Search for **Google Calendar API**, open it, and click **Enable**.

## 3. Set up the login screen (OAuth consent)

1. Go to **APIs & Services > OAuth consent screen** (it may be called
   **Google Auth Platform**). Click **Get started**.
2. App name: `Smart Study Planner`. Support email: the test account.
3. Audience: **External**. Contact email: the test account. Accept and
   click **Create**.
4. Open **Audience** and, under **Test users**, click **Add users**. Add the
   test account (and Chirayu's account if he will run it too).

The app stays in **Testing** mode. That is fine for this project: only the
test users can log in.

## 4. Create the credentials file

1. Open **Clients** (or **APIs & Services > Credentials**) and click
   **Create client** (or **Create credentials > OAuth client ID**).
2. Application type: **Desktop app**. Name: `planner-desktop`. Click **Create**.
3. Click **Download JSON**.
4. Rename the file to `credentials.json` and move it into the
   `smart-study-planner/` folder (next to `pyproject.toml`).
5. Check that git will ignore it. This must print `credentials.json`:

   ```bash
   git check-ignore credentials.json
   ```

**Never commit, upload or paste `credentials.json` or `token.json`.** To share
with Chirayu, send the file privately (not through GitHub), or he can download
his own from the same project.

## 5. Add test exams to the calendar

In <https://calendar.google.com> (signed in as the test account), add
**all-day** events in the next 60 days with titles like:

- `EXAM: COSC329`
- `EXAM: MATH221`
- `EXAM: ENGL112`

The text after `EXAM:` must be a subject ID from `data/sample_students.json`.
Spaces and upper/lower case do not matter.

## 6. Try it

```bash
uv run python -m smart_study_planner.calendar.check_calendar
```

1. A browser opens. Choose the test account.
2. Google says **"Google hasn't verified this app"**. This is normal in Testing
   mode: click **Continue**.
3. Allow access to calendar events.
4. The terminal prints the exams it found. A `token.json` file is saved so you
   do not need to log in next time.

This command only reads the calendar; it does not change anything.

## Problems

| Message | What to do |
|---|---|
| `credentials.json not found` | Step 4: the file must be in `smart-study-planner/` with exactly that name. |
| `access_denied` or "app is blocked" | Step 3.4: add the account you are logging in with as a test user. |
| `Google Calendar API has not been used in project` | Step 2: enable the API, wait a minute, try again. |
| Worked before, now login fails | In Testing mode, saved logins expire after 7 days. Delete `token.json` and run again. |
| `Connected, but no events` | Step 5: check the titles start with `EXAM:` and the dates are within 60 days. |
