# Mafia Bot setup guide

This guide takes you from nothing to a working bot in new Slack channels. No coding experience is needed. Follow the steps in order.

## What you need

- A Slack workspace
- A Google account and a payment card (the setup below fits Google Cloud's free tier)
- About an hour

**Words you'll see**

- **VM (virtual machine):** a computer you rent from Google that stays on all the time.
- **Terminal:** a window where you type commands. Paste one line at a time and press Enter.
- **Token:** a secret password that lets the bot connect to Slack. Never share it or upload it to GitHub.

## Part 1: Make the Slack channels

You can name them anything, does not matter :P!

## Part 2: Create the Slack app

If Mafia Bot is already installed in your workspace, don't make a second one. Skip to Part 3, and reuse the two tokens you already have.

1. Unzip `mafia-bot.zip` on your own computer.
2. Go to <https://api.slack.com/apps> and click **Create New App**, then **From a manifest**.
3. Choose your workspace.
4. Open `manifest.yaml` in any text editor, copy everything, and paste it into the YAML box, replacing what's there.
5. Click **Next**, then **Create**.
6. Under **Basic Information**, find **App-Level Tokens** and click **Generate Token and Scopes**. Name it anything, add the scope `connections:write`, and generate it. Copy the token that starts with `xapp-`.
7. In the left menu, click **Install App**, then install it to your workspace. Copy the **Bot User OAuth Token**, which starts with `xoxb-`.

## Part 3: Add the bot and collect channel IDs

In **each** channel from Part 1:

1. Type `/invite @Mafia Bot` and press Enter.
2. Click the channel name at the top.
3. Scroll to the bottom of the window and copy the **Channel ID** (it usually starts with `C`).

Write down which ID belongs to which channel.

## Part 4: Create the free computer

1. Go to <https://console.cloud.google.com> and sign in. Set up billing and a project if asked.
2. Open the menu (☰), then **Compute Engine**, then **VM instances**. Enable Compute Engine if asked.
3. Click **Create instance** and set:
   - **Region:** `us-central1`, `us-east1` or `us-west1`
   - **Machine type:** `e2-micro`
   - **OS and storage:** click **Change**, choose **Debian**, **Standard persistent disk**, 30 GB or less
   - **Backups or snapshots:** off
4. Click **Create** and wait for the green checkmark.

The price estimate on this page may not subtract the free tier. To be warned about charges, go to **Billing**, then **Budgets & alerts**, and create a small budget. It sends email but doesn't stop charges.

## Part 5: Install the bot

1. On the VM's row, click **SSH**. A terminal window opens.
2. Click **Upload file** at the top and choose `mafia-bot.zip`.
3. Run these, one at a time:

```bash
sudo apt update
sudo apt install -y docker.io unzip
unzip mafia-bot.zip
cd mafia-bot
cp env.example .env
nano .env
```

4. You're now in a text editor. Replace each placeholder with your own values:

```
SLACK_BOT_TOKEN=xoxb-your-token
SLACK_APP_TOKEN=xapp-your-token
MAIN_CHANNEL_ID=your-main-id
VILLAINS_CHANNEL_ID=your-villains-id
MODS_CHANNEL_ID=your-moderators-id
LOG_CHANNEL_ID=your-log-id
```

Use no spaces around `=` and no quotes. If you have no log channel, delete the last line.

5. Press **Ctrl+O**, then **Enter** to save. Press **Ctrl+X** to exit.
6. Build and start the bot:

```bash
sudo docker build -t mafia-bot .
sudo docker run -d --name mafia-bot --restart unless-stopped --env-file .env -v "$PWD/data:/app/data" mafia-bot
sudo docker logs -f mafia-bot
```

When the log says the Bolt app is running, press **Ctrl+C**. This only closes the log. The bot keeps running, and you can close the window.

Hooray! Yippee!

## Common tasks

Run these in the VM terminal. Start with `cd mafia-bot`.

**Move to new channels:** invite the bot to them, run `nano .env`, change the IDs, then recreate the bot (below).

**Recreate the bot** (needed after editing `.env`):

```bash
sudo docker rm -f mafia-bot
sudo docker run -d --name mafia-bot --restart unless-stopped --env-file .env -v "$PWD/data:/app/data" mafia-bot
```

If you changed `bot.py`, run `sudo docker build -t mafia-bot .` first.

**Start a fresh game** (erases all votes and returns to Night):

```bash
sudo docker stop mafia-bot
sudo rm -f data/state.json
sudo docker start mafia-bot
```

## If something goes wrong

First, look at the log:

```bash
sudo docker logs --tail 30 mafia-bot
```

| Problem                                 | Fix                                                                                       |
| --------------------------------------- | ----------------------------------------------------------------------------------------- |
| `KeyError: 'SOMETHING'`                 | That line is missing or misspelled in `.env`. Fix it and recreate the bot.                |
| `invalid_auth`                          | A token is wrong or in the wrong line.                                                    |
| `not_in_channel` or `channel_not_found` | Invite the bot to the channel and check the ID.                                           |
| `name "/mafia-bot" is already in use`   | Run `sudo docker rm -f mafia-bot`, then run it again.                                     |
| Slack says the app didn't respond       | Check the bot is running with `sudo docker ps`.                                           |
| "You can't vote here right now"         | Wrong channel for this phase. Villains vote at Night, everyone votes in Main chat by Day. |

## After the game

To avoid any future charges, delete the VM: **Compute Engine**, **VM instances**, select it, then **Delete**.
