# News NewsMoose Application
## Getting Started

This document provides guidance on how to setup and run News.

## Prerequisites

Python 3.11 is required to be installed on your system.

## Local setup

Take note that this setup is for a Windows operating system using command prompt. If you have a MacOS or Linux setup, the commands will differ. Please refer to MacOS or Linux terminal documentation for equivalent commands. Clone the github repository for the application.

1. **Clone Github repository**

To access/download the project, clone ```https://github.com/cronjefj-coder/News-App``` github repository and store the project in your preferred project folder.

2. **Setup an isolated Python virtual environment:**

To setup a virtual environment on your system, navigate to your project directory where the github repository is stored and use the following command in command prompt.
```cmd
pip -m venv env_name
```

To activate the environment,  run
```cmd
env_name\Scripts\activate
```
Ensure that you are within the directory where the environment was created.

3. **Upgrade pip and install project dependencies:**

Make sure you have the latest pip version by running
```cmd
python -m pip install --upgrade pip
```

Run the following command for project dependencies:
```cmd
python -m pip install -r requirements.txt
```

4. **Database setup:**
   
This is the setup for using MariaDB as a datbase. From the command prompt, log in to the MariaDB command line as a root user with your password.
```cmd
mysql -u root -p
```
Once you are logged in, enter the following query to create the database:
```sql
CREATE DATABASE your_database_name CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
EXIT;
```
You can replace 'your_database_name' with any name you want as a database name. Once you have created the database, update the database settings inside the Django settings.py file:
```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': 'your_database_name',
        'USER': 'root',
        'PASSWORD': 'your_password',
        'HOST': 'localhost',
        'PORT': '3306',
    }
}
```
Change the NAME to your created database name and replace 'your_password' with your MariaDB password. Once the settings have been updated, run the following in command prompt. Ensure you are in your project directory:
```cmd
python manage.py migrate
```
to ensure the database is up to date.

5. **Group setup:**

After you have updated the database, run in command prompt:
```cmd
python manage.py group_setup
```
to create and setup the groups and permissions.

6. **Admin superuser:**

If you want access to the Django administration section of the application, you will have to create an admin superuser by running in command prompt
```cmd
python manage.py createsuperuser
```

7. **Run the application:**

To run the application use the command in command prompt.
```cmd
python manage.py runserver
```
This will start the local server http://127.0.0.1:8000/. You can open your preferred browser and navigate to the server url. NOTE to access Django admin, add 'admin/' to the back of the server url.

## Application Features:

When you have navigated to the server url, the application will a Welcome page. The welcome page will have previews of the latest articles and newsletters. To access full articles or newsletters, you must register.

1. **Registration**

Registration offers the following roles:
- Editor
- Reader
- Journalist
  
Each of the roles are separately explained as their own sections later in this document. Once registration is completed, you will be redirected to the respective dashboard of the specific role. Note that if you want to register for multiple roles, you will have to use different usernames for each account.

2. **Forgot password**

You will have the ability to reset your password once you have registered. To reset a password, simply click on the Forgot Password link in the login screen. Note that you will only have 10 minutes to reset your password. After the 10 minutes, you will have to follow the Forgot Password link again if you want to reset the password.

3. **Readers**

As a Reader, you will have access to all published articles and newsletters. Content is divided into two main categories, namely, independent and publisher specific. All independent content will show up directly on your dashboard. To see publisher specific content, select the available publishers.

You can also subscribe to either a specific journalist or to a publisher. Subscription options will be available either on top of an article or inside the publisher portals. Once subscribed, you can manage your subscriptions by selecting the subscriptions tab on the navigation bar. For all subscriptions, you will receive an email every time new articles are published by the respective journalist or publisher.

4. **Journalists**

As a journalist you will be able to create articles and newsletters as content. Once you log in, your dashboard will show all content that you have created and that has been approved and published by an editor. To start creating content, there are links on your dashboard to create independent content. If you are linked to a publisher, scroll down to your linked publishers on your dashboard, enter the publisher's dashboard by clicking the respective publisher and you will find buttons to create content for that specific publisher.

- **Article creation and editing:**

  After creating an article and saving it for the first time, this article will move to your Workspace (link in the navigation bar). In your workspace, you can edit articles that have not yet been submitted for review. Once you are satisfied with the article, submit it for review. The article will be sent to editors (either for a publisher or independently) for review and approval. Once the editor approves the article, it will be published and you will find it on your dashboard under your published content, if it was independently published. For publisher articles, go to the respective publisher and you will find the published article under the publisher content.

- **Newsletter creation and editing:**
  
  Initial creation of newsletters will only allow you to specify a title and description of the newsletter. Once you have entered those fields, save the newsletter and it will move to your Workspace. Within the workspace, click on the newsletter to start adding articles to your newsletter. Once you are satisfied with the content, you can submit for review and the newsletter will follow the same review and approval process as articles.

6. **Editors**

As an editor, you can have either an independent editing role or belong to a publisher. Note you cannot have both roles. As an independent editor, you will be able to review and approve independent content created by journalists. When you are linked to a publisher, only content for those specific publishers can be reviewed and approved.

Content available for review will be visible on your dashboard for you to accept. Once you accepted the content for review, it will move down to under review on your dashboard where you can access it and after review, you can approve and publish the relevant content.

- **Publisher management:**
  
 As an editor, you have the ability to create a publisher. Once you have created a specific publisher, you will be assigned as the managing editor of that publisher. You will only be able to manage publishers that you have created. To create a new publisher, click on the button on your dashboard and enter the name and a description. Once saved, you will be able to access your managed publishers on your dashboard for further editing and assigning of editors and journalists.

## API endpoints:

The application also includes API endpoints for some of the features. Note the server domain must precede these paths. The following endpoints are available:

- api/register/: registration of users.
- api/articles/: View articles.
- api/articles/<article id>/: View a specific article.
- api/articles/create/: create articles.
- api/articles/<article id>/update/: Edit articles.
- api/articles/<article id>/delete/: Delete articles.
- api/article/approved/: Logging an article once it has been approved by an editor.

## After app usage:

Do take note that after you have used the application and closed your browser, the server must be stopped. Within the command prompt terminal, navigate to the bottom and press CTRL-C to stop the server.

Also note to deactivate your virtual environment when you are done with the application. In the command prompt terminal, type 
```cmd
deactivate
```
and the virtual environment will be deactivated.
