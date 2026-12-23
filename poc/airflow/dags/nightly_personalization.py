"""Every night at 02:37 in Riyadh: score customers, build the lists, train the model."""
import pendulum
from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG

RUN = "/opt/sanad/bin/python -m sanad.personalization.job"

with DAG(
    dag_id="nightly_personalization",
    schedule="37 2 * * *",
    start_date=pendulum.datetime(2026, 12, 1, tz="Asia/Riyadh"),
    catchup=False,
    max_active_runs=1,
    default_args={"retries": 2, "retry_delay": pendulum.duration(minutes=2)},
    tags=["sanad"],
    doc_md="Each step reads and writes the stores only, so any step can be retried alone. Customers keep seeing last night's results until a step finishes.",
) as dag:
    score = BashOperator(task_id="score_customers", bash_command=f"{RUN} score")
    lists = BashOperator(task_id="publish_lists", bash_command=f"{RUN} lists")
    train = BashOperator(task_id="train_two_tower", bash_command=f"{RUN} train")
    score >> lists >> train
