# Deploying to Render

This guide will help you deploy the Fuel Tracker app to Render.

## Quick Deploy Steps

### Option 1: Using Render Dashboard (Recommended)

1. **Push your code to GitHub**
   - Create a GitHub repository
   - Push all your code to it

2. **Create a new Web Service on Render**
   - Go to [Render Dashboard](https://dashboard.render.com)
   - Click "New +" → "Web Service"
   - Connect your GitHub repository
   - Select the repository with your Fuel Tracker code

3. **Configure the Service**
   - **Name**: `fuel-tracker` (or any name you prefer)
   - **Environment**: `Python 3`
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `gunicorn app:app`
   - **Plan**: Choose Free or Paid plan

4. **Set Environment Variables**
   - Click on "Environment" tab
   - Add a new environment variable:
     - **Key**: `SECRET_KEY`
     - **Value**: Generate a random secret key (you can use: `python -c "import secrets; print(secrets.token_hex(32))"`)

5. **Deploy**
   - Click "Create Web Service"
   - Render will automatically build and deploy your app
   - Your app will be available at: `https://your-app-name.onrender.com`

### Option 2: Using render.yaml (Advanced)

If you've added the `render.yaml` file, you can use Render's Blueprint feature:

1. Push your code to GitHub
2. In Render Dashboard, click "New +" → "Blueprint"
3. Connect your repository
4. Render will automatically detect `render.yaml` and configure everything

## Important Notes

- **Database**: The SQLite database will be stored in the filesystem. On Render's free tier, the filesystem is ephemeral (data may be lost on restarts). Consider upgrading to a paid plan or using a PostgreSQL database for production.

- **First Login**: After deployment, log in with:
  - Username: `frandsen`
  - Password: `admin` (change this immediately!)

- **Custom Domain**: You can add a custom domain in the Render dashboard under your service settings.

## Troubleshooting

- If the app doesn't start, check the logs in Render dashboard
- Make sure all dependencies are in `requirements.txt`
- Verify the `SECRET_KEY` environment variable is set
- Check that the port is correctly configured (Render sets `PORT` automatically)

## Updating the App

Simply push changes to your GitHub repository, and Render will automatically redeploy your app.

