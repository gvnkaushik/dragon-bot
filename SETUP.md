# Dragon bot setup (one time). A computer is easiest.

1. Instagram: switch @dragging.on to a professional account (Business or Creator;
   choose Business if Creator gives errors).
2. Phone notifications: install the "ntfy" app, tap +, subscribe to a long random
   name such as dragon-7hq2k9x4m1. Anyone who knows the name can read it.
3. GitHub: create a PUBLIC repository and upload everything in this folder, keeping
   the folders. Check that .github/workflows/post.yml exists (it is a hidden folder).
4. Repository Settings > Pages > Source: "GitHub Actions".
5. Meta: at developers.facebook.com create an app and add the Instagram product.
   Open "API setup with Instagram business login", add @dragging.on (accept the
   tester invite if asked), press "Generate token", copy it. Permissions needed:
   instagram_business_basic, instagram_business_content_publish,
   instagram_business_manage_insights.
6. Optional, for fresh AI quotes: get a free key at aistudio.google.com.
7. GitHub token for renewing the login: your profile Settings > Developer settings >
   Fine-grained tokens. Only this repository; permission "Secrets: Read and write".
   Note its expiry date and pick the longest you can.
8. Repository Settings > Secrets and variables > Actions, add:
   IG_TOKEN, NTFY_TOPIC, GH_PAT, GEMINI_API_KEY (optional).
9. Actions tab: run "Renew Instagram login" once (Meta only refreshes tokens older
   than 24 hours, so do this the next day). Then run "Post dragon reel" once and
   check your phone and Instagram.

## Your own quotes
On GitHub open my_quotes.txt, tap the pencil, add one quote per line, and commit.
They are posted next, ahead of the automatic ones. They are not filtered.

## Your own music
Upload files to the music folder. Use only tracks whose licence allows reuse (CC0 is
the safest). Once there is one, the bot stops making its own.

Never paste tokens or keys into the files or into a chat.
To stop posting: Actions tab > Post dragon reel > ... > Disable workflow.
