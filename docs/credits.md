# Accounts and credits

What the hackathon gives participants and what we have redeemed. Never a code, key or password here ([SEC-1]); those go to `.env`. Ticket: #i8.

State on 5 December 2026, 16:45 PT. Rows marked "Discord" come from the organisers' posts in the Discord announcements channel on 5 December, as pasted by Felix; they are not checked against the sites themselves ([EVID-1]).

| What | Amount | Where | State | Account | Until |
|---|---|---|---|---|---|
| PangeAI toolkit (MCP server, 8 tools, 40 layers) | Free hackathon account, no credit balance | Sign-up link in [research/pangeai-mcp.md](research/pangeai-mcp.md) | **Live** for Felix: signed up, MCP signed in, `list_layers` answered | Felix, personal organization, plan "Free" | "A date the Company announces" (participation agreement); not announced yet |
| Modal compute credits | "$250" per participant, as heard at the briefing (Felix's notes). The Discord post states no amount: "giving every MomenTUM hacker free compute credits for serverless GPUs" | A Fillout form; the link carries the credit code, so it is not in git: Discord announcements channel, 5 Dec. The form asks for name, contact email, the Modal workspace name and the code, and needs a Modal account first | **Redeemed, $250.00 visible at setup** in the dashboard (grant "TUM.ai SF Hackathon", status Active). CPU and Tesla T4 jobs run. An earlier direct T4 request was refused for a missing payment method; a fresh direct test succeeded after Felix shared a support reply saying it should be fixed. How to run: [modal.md](modal.md) | Felix, Modal workspace `felix-95`, plan Starter; contact email on the form felix@schaefer-eu.de | 31 December 2027 (dashboard) |
| Anthropic (Claude Platform) credits | Not stated (Discord) | First a survey, the Google Form "Claude Student Survey \| MomenTUM Hackathon" (about 2 minutes); "afterwards you will be able to claim your tokens" on a Claude Platform offers page. Links: Discord announcements channel, 5 Dec | **Not claimed.** Needs Felix's go | None yet | Not known |
| Devin (Cognition) access | "All hackers" get access, no amount stated (Discord). Cognition also runs a challenge | trydevin.ai/momentum-hackathon-sf, by signing in | **Not claimed.** Needs Felix's go | None yet | Not known |

Prize credits are not participant credits: $5k, $3k and $2k Modal credits and the Devin and OpenAI credits on the Luma page go to winners.

## What each could pay for

- **Modal:** GPU time for training the bonus model (+10 points: a model that spots what stands in a hazard zone from satellite images) and for rendering fly-through footage for the film (Flair, 40 points). Our own compute is the fallback: fwork-compute.md
- **PangeAI:** the numbers themselves. 60 points (Hazard-proof, Smart, Sustainable) rest on numbers the judges re-run with this toolkit

## Open

- Settled by the organisers on 5 December: the Free plan has all Pro features for hackathon attendees even though the app does not say so (13:18), and there is no credit system, PangeAI/Geoffrey usage is unlimited during the hackathon (13:41). Source: [raw/organiser-chat-1205.md](raw/organiser-chat-1205.md). Do not upgrade
- Modal: the $250 usage limit must not be raised without Felix's go; adding a payment method remains his decision
- Modal: whether teammates use the same code or get an own one. The form credits one named workspace, so each teammate needs an own Modal account and an own form submission
- Each teammate signs up at PangeAI on an own account; the sign-up is per person

## The hackathon website and the event (Discord)

- Teams, submissions and judging run on https://internal.momentum.tum-ai.com/. "You must use the same mail that you signed up for Luma with"
- Team and challenge selection closed at 13:30 PT on 5 December, teams of up to 3. Challenges were assigned at 14:07 PT and are shown in that tool
- Kick-off post: "$9K+ in cash prizes, $100K+ in credits distributed". Sponsors named: Anthropic, OpenAI, Cognition, Modal, Headline, Antler, Rosberg Ventures, Chalk, Hone, PangeAI, Dryft, Attention Engineering, Proregal
- Venue: Antler HQ, 144 Townsend St, San Francisco
