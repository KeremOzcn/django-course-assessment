# OnlineCourse Assessment

A Django application for publishing course lessons and running graded assessments. Instructors manage lessons, questions, and choices in Django Admin. Learners create an account, enroll, take the assessment, and review their score and answers.

## Run locally

Use Python 3.12.

```sh
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo
python manage.py createsuperuser
python manage.py runserver 127.0.0.1:8000
```

Open the course catalog at `http://127.0.0.1:8000/onlinecourse/` and the admin site at `http://127.0.0.1:8000/admin/`. The sample course covers models, URL routing, and form handling. At least 80% is required to pass. Each question awards its points when the selected answers match its full set of correct choices. Submitted answers and results are stored per enrollment.

```sh
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
```

The configuration is for local development. An environment-provided `DJANGO_SECRET_KEY` keeps local sessions valid across restarts. The database, environment files, and uploaded media are ignored by Git.

## Attribution

The project adapts [IBM Developer Skills Network’s OnlineCourse starter](https://github.com/ibm-developer-skills-network/tfjzl-final-cloud-app-with-database/tree/185b62358f6f6c4ac4d076158ce25d5b4dfc4236) under the [Apache-2.0 license](LICENSE). The assessment implementation and tests were created with AI assistance. [Bootstrap CSS](onlinecourse/static/onlinecourse/vendor/bootstrap.min.css) is distributed under its [MIT license](onlinecourse/static/onlinecourse/vendor/bootstrap-LICENSE.txt).
