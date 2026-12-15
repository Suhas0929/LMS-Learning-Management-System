from django.db import models


class LmsUser(models.Model):
    user_id = models.AutoField(primary_key=True, db_column="USER_ID")
    student_code = models.CharField(max_length=24, unique=True, db_column="STUDENT_CODE")
    first_name = models.CharField(max_length=80, db_column="FIRST_NAME")
    last_name = models.CharField(max_length=80, db_column="LAST_NAME")
    email = models.CharField(max_length=160, unique=True, db_column="EMAIL")
    mobile_number = models.CharField(max_length=24, unique=True, db_column="MOBILE_NUMBER")
    role = models.CharField(max_length=20, default="STUDENT", db_column="ROLE")
    status = models.CharField(max_length=20, default="PENDING_OTP", db_column="STATUS")
    total_xp = models.IntegerField(default=0, db_column="TOTAL_XP")
    current_level = models.IntegerField(default=1, db_column="CURRENT_LEVEL")

    class Meta:
        managed = False
        db_table = "LMS_USERS"


class LmsCourse(models.Model):
    course_id = models.AutoField(primary_key=True, db_column="COURSE_ID")
    title = models.CharField(max_length=180, db_column="TITLE")
    slug = models.CharField(max_length=180, unique=True, db_column="SLUG")
    difficulty = models.CharField(max_length=20, db_column="DIFFICULTY")
    xp_reward = models.IntegerField(default=500, db_column="XP_REWARD")
    is_published = models.IntegerField(default=0, db_column="IS_PUBLISHED")

    class Meta:
        managed = False
        db_table = "LMS_COURSES"
