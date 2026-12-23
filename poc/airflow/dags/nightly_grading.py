"""Every night at 03:37 in Riyadh: a second model reads 5% of the day's answers and sends the bad ones to a person."""
import pendulum
from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG, Param

RUN = "/opt/sanad/bin/python -m sanad.quality.nightly"

with DAG(
    dag_id="nightly_grading",
    schedule="37 3 * * *",                       # after the training, so they never share the graphics card
    start_date=pendulum.datetime(2026, 12, 1, tz="Asia/Riyadh"),
    catchup=False,
    max_active_runs=1,
    params={"share": Param(0.05, type="number", exclusiveMinimum=0, maximum=1, description="Share of the last 24 hours' answers to read")},
    default_args={"retries": 1, "retry_delay": pendulum.duration(minutes=2)},
    tags=["sanad"],
    doc_md="The judge must first agree with people on labelled answers. If it doesn't, nothing is graded. No customer waits for any of this.",
) as dag:
    check = BashOperator(task_id="check_the_judge", bash_command=f"{RUN} check")
    grade = BashOperator(task_id="grade_answers", bash_command=f"{RUN} grade {{{{ params.share }}}}")
    alarm = BashOperator(task_id="weekly_alarm", bash_command=f"{RUN} alarm", retries=0)
    check >> grade >> alarm
