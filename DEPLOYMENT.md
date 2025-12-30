# IntraAudit Deployment Guide

## Prerequisites

- Git installed
- GitHub account
- Railway/Heroku account

---

## Option 1: Deploy to Railway (Recommended)

### Step 1: Initialize Git Repository

```bash
cd /Users/connorstevenson/Documents/code/omar/intra-aduit-django/intraAudit
git init
git add .
git commit -m "Initial commit - ready for deployment"
```

### Step 2: Push to GitHub

1. Create a new repository on GitHub (keep it PRIVATE for your proprietary code)
2. Follow GitHub's instructions to push your code:

```bash
git remote add origin https://github.com/YOUR_USERNAME/intraaudit.git
git branch -M main
git push -u origin main
```

### Step 3: Deploy on Railway

1. Go to [railway.app](https://railway.app)
2. Sign up with GitHub
3. Click "New Project"
4. Select "Deploy from GitHub repo"
5. Choose your IntraAudit repository
6. Railway will automatically detect Django and deploy!

### Step 4: Set Environment Variables in Railway

In Railway dashboard, go to your project → Variables → Add these:

**REQUIRED Variables:**
```
DJANGO_SECRET_KEY=generate-a-new-secret-key-here
DEBUG=False
ALLOWED_HOSTS=your-app.railway.app
STRIPE_SECRET_KEY=sk_live_your_live_stripe_key
STRIPE_WEBHOOK_SECRET=whsec_your_production_webhook_secret
```

**How to generate a Django secret key:**
```bash
python -c 'from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())'
```

**Important Notes:**
- Use LIVE Stripe keys in production (start with `sk_live_...`)
- Get Stripe keys from: https://dashboard.stripe.com/apikeys
- Never use test keys in production
- The webhook secret comes from your Stripe webhook configuration
- See `.env.example` file for the complete list of variables

### Step 5: Run Initial Database Migration

In Railway dashboard → Settings → add this to the deploy command:

```
python manage.py migrate && gunicorn intraAudit.wsgi:application
```

---

## Making Updates After Deployment

### The Update Process (Git Workflow):

1. **Make changes locally** - edit your code as normal
2. **Test locally** - make sure everything works
3. **Commit your changes**:
   ```bash
   git add .
   git commit -m "Description of what you changed"
   ```
4. **Push to GitHub**:
   ```bash
   git push origin main
   ```
5. **Automatic Deployment** - Railway/Heroku will automatically deploy the new version!

### Example Update Workflow:

```bash
# You made a bug fix in views.py
git status                          # See what changed
git add intraAuditApp/views.py      # Stage the file
git commit -m "Fix bug in audit processing"
git push origin main                # Push to GitHub

# Railway automatically deploys in 1-2 minutes!
```

---

## Important Notes for Production

### 1. Database
- **Development**: SQLite (what you're using now)
- **Production**: You'll need PostgreSQL
  - Railway provides this automatically
  - Your data will persist between deployments

### 2. Static Files
- Run `python manage.py collectstatic` before deploying
- Railway handles this automatically

### 3. Environment Variables
- **NEVER** commit secrets to Git
- Always use environment variables in production
- Different values for dev vs. production

### 4. Stripe Webhooks
- Update webhook URL in Stripe dashboard to your production URL
- Use LIVE API keys (not test keys) for production

---

## Monitoring Your Deployed App

### Check Logs (Railway):
1. Go to your project
2. Click "Deployments"
3. Click on the latest deployment
4. View logs to see errors

### Common Issues:

**Issue: Static files not loading**
```bash
# Solution: Run collectstatic
python manage.py collectstatic --noinput
```

**Issue: Database errors**
```bash
# Solution: Run migrations
python manage.py migrate
```

**Issue: App crashes on startup**
- Check logs for Python errors
- Verify all environment variables are set
- Make sure requirements.txt is up to date

---

## Rollback (If Something Goes Wrong)

### On Railway:
1. Go to Deployments
2. Find a working deployment
3. Click "Redeploy"

### On Git:
```bash
git log                    # Find the commit you want to go back to
git revert <commit-hash>   # Undo the changes
git push origin main       # Deploy the revert
```

---

## Cost Estimates

### Railway:
- Free: $5/month credit (good for starting)
- Paid: ~$5-20/month depending on usage

### Heroku:
- Free tier ended, minimum ~$7/month

### DigitalOcean:
- Starting at $12/month

---

## Security Checklist Before Going Live

- [ ] DEBUG = False in production
- [ ] Generated new SECRET_KEY for production
- [ ] Using PostgreSQL (not SQLite)
- [ ] HTTPS enabled (automatic on Railway/Heroku)
- [ ] Changed Stripe to LIVE keys
- [ ] Updated ALLOWED_HOSTS
- [ ] Set up regular database backups
- [ ] Keep repository PRIVATE on GitHub

---

## Next Steps

1. Set up a custom domain (optional)
2. Configure email service (for password resets)
3. Set up monitoring/error tracking (Sentry)
4. Enable automated backups
5. Add SSL certificate (automatic on most platforms)

---

**Questions?** Check the platform-specific documentation:
- Railway: https://docs.railway.app
- Heroku: https://devcenter.heroku.com

© 2025 Connor Stevenson
