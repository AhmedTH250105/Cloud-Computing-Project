# WebAssembly Versus Containers for Serverless Functions

This project compares native Python, Docker, and WebAssembly/WASI for small
serverless-style workloads. Docker is the container baseline. The workloads are
Hello World, Mandelbrot generation, matrix multiplication, and text-file
processing. Benchmarks report function execution time and runtime end-to-end
time, and verify result hashes where supported.

**Team:** Ahmed Tamer, Alhussein Ahmed, Yahia Ahmed, Youssef Nasser

**Repository:** [Cloud Computing Project](https://github.com/AhmedTH250105/Cloud-Computing-Project)

## Current status

- All four workloads run locally; file processing was also run on EC2.
- A fresh clone of public `main` at `59d2975` was set up on Python 3.13 on
  2026-12-19. Requirements and `wasi-python` installed, deterministic inputs
  generated, the Docker image built, and the Mandelbrot, matrix, and file
  benchmark runners passed across Native, Docker, and WebAssembly.
- The file-processing runner can download inputs from S3 using the EC2 instance
  role and upload benchmark and transfer-timing CSVs to S3.
- The AWS setup includes a custom VPC, an EC2 instance, encrypted EBS, an S3
  bucket, an S3 gateway endpoint, and an EC2 IAM role.
- B3 storage evidence is verified: S3 versioning and Block Public Access are
  enabled, default encryption is SSE-S3, and the benchmark root volume is
  12 GiB gp3 and encrypted.
- Four IAM users have been created for the team, each with the same
  prefix-scoped, read-only S3 policy. No passwords or access keys were created.
- B5 route-table entries and security-group rules are verified. B7 CloudWatch
  logging, the CPU/memory dashboard, and the CPU alarm are deployed; the alarm
  has been verified in the `OK` state.
- B6 is deployed: an internet-facing ALB serves a two-AZ private Auto Scaling
  group with two healthy targets. The CPU target-tracking policy is configured
  at 50%; automatic scale-out was not verified.

## AWS architecture

![Draft diagram of the deployed AWS architecture](reports/aws_architecture.png)

The deployment is in `eu-north-1` (Europe/Stockholm). The custom
`cloud-wasm-vpc` (`vpc-00b14d030faf1ff32`) uses CIDR `10.0.0.0/16` and spans
`eu-north-1a` and `eu-north-1b`. Its public subnets are
`cloud-wasm-subnet-public1-eu-north-1a` (`10.0.0.0/20`) and
`cloud-wasm-subnet-public2-eu-north-1b` (`10.0.16.0/20`); both use
`cloud-wasm-rtb-public`. The private subnets are
`cloud-wasm-subnet-private1-eu-north-1a` (`10.0.128.0/20`) and
`cloud-wasm-subnet-private2-eu-north-1b` (`10.0.144.0/20`), with
AZ-specific route tables. The public route table connects to `cloud-wasm-igw`.
The S3 gateway endpoint `cloud-wasm-vpce-s3` is associated with
`cloud-wasm-rtb-private1-eu-north-1a` and
`cloud-wasm-rtb-private2-eu-north-1b`. No NAT Gateway was created. The
public route table has `0.0.0.0/0` -> Internet Gateway and `10.0.0.0/16` ->
local routes. Each private route table has an Active S3 prefix-list route
(`pl-c3aa4faa`) → `vpce-048093f3c45fe36be` and the local route; neither has a
NAT/default internet route. The B6 Auto Scaling group uses both private
subnets; its demo service does not need S3 access.
EC2 benchmark is in the public subnet, whose route table is not associated with
the gateway endpoint, so its S3 API traffic uses the public route through the
Internet Gateway. The endpoint is not on the current benchmark data path. The
benchmark EC2 instance is an Ubuntu `c7i-flex.large` with a 12 GiB encrypted
gp3 root volume and SSH restricted to the operator's current public IP. It uses
Availability Zone `eu-north-1a`, subnet
`subnet-0463ef46b5e7c0b79`, and AMI `ami-040bf97b1644734d8`. The
`c7i-flex.large` size was selected after the WASI workload was OOM-killed on the
smaller `t3.small`; the larger instance provides 4 GiB RAM. Setup was performed
manually for the benchmark instance. B6 instances use the project
`scripts/b6_asg_user_data.sh` bootstrap. The benchmark EC2 key-pair name is
`cloud-wasm-ec2-key`.

The private S3 bucket has `raw/`, `processed/`, and `results/` prefixes. Block
Public Access and versioning are enabled; default encryption is SSE-S3. S3
Standard is retained because the project data is actively read during benchmark
runs and analysis. `CloudWasmEc2S3Role` is attached to EC2 and grants scoped
access to the input and result prefixes. The workflow uses temporary role
credentials from EC2 instance metadata; no AWS access keys belong in this
repository.

## Team IAM setup

The rubric's four IAM users have been created and verified:
`ahmed-tamer`, `alhussein-ahmed`, `yahia-ahmed`, and `youssef-nasser`. Each user
has the customer-managed `CloudWasmProjectMemberReadOnly` policy attached
directly. It permits listing only the `raw/` and `results/` prefixes and reading
objects there; it does not grant writes, EC2 control, or IAM administration.
The policy source is
[`iam/project_member_read_only_policy.json`](iam/project_member_read_only_policy.json);
replace every `REPLACE_WITH_BUCKET_NAME` placeholder before reusing it.

These IAM users have no console passwords or access keys. The EC2 benchmark
continues to use its separate instance-profile role for S3 reads and result
uploads. In this AWS account experience, human console access should be granted
through the account's Team feature, not by adding console credentials to these
IAM users. No passwords or access keys belong in the repository.

## Project layout

```text
benchmarks/       Workload implementations
data/input/       Deterministic matrix and text inputs
docker/           Docker image definition
cloudwatch/       CloudWatch Agent and dashboard configuration
iam/              Least-privilege team policy template
results/          Raw benchmark CSVs, including EC2 and S3-backed results
reports/          Charts, architecture image, and progress/final-report drafts
scripts/          Data/diagram generation, benchmark runners, analysis, and report generation
```

## Local setup (Windows PowerShell)

Use Python 3.13 for the native local environment. Install Docker Desktop and
the `wasi-python` command for WebAssembly runs.

```powershell
py -3.13 -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip install wasi-python
```

Generate deterministic inputs and run the benchmarks:

```powershell
python scripts\generate_matrix_data.py
python scripts\generate_file_data.py
docker build -t hello-world-docker -f docker\Dockerfile .
python scripts\benchmark_runner.py
python scripts\run_matrix_experiment.py
python scripts\run_file_experiment.py
```

Analyze results and regenerate charts:

```powershell
python scripts\analyze_results.py
python scripts\analyze_matrix_results.py
python scripts\analyze_file_results.py
python scripts\analyze_file_results.py results\file_processing_ec2_results.csv
python scripts\analyze_file_results.py results\file_processing_s3_results.csv
```

The file analyzer writes charts under `reports/`. It validates that the
environment result hashes match before producing summaries.

## B6 load balancing and Auto Scaling

The internet-facing Application Load Balancer `cloud-wasm-b6-alb` listens on
HTTP port 80 in the two public subnets and forwards to
`cloud-wasm-b6-targets` on HTTP port 8080. The target group's `/health` check
and both targets were verified healthy. The demo endpoint `/` returns the
serving instance hostname; `/health` returns `ok`.

The Auto Scaling group `cloud-wasm-b6-asg` uses launch template
`cloud-wasm-b6-template` and spans the two private subnets. Its minimum,
desired, and maximum capacities are 2, 2, and 3. It launches `t3.micro`
instances with encrypted 8 GiB gp3 root volumes. The app security group permits
port 8080 only from the ALB security group. No SSH key or NAT Gateway is used.
The checked-in user-data script starts a dependency-free Python HTTP server as
a systemd service without downloading packages.

Target tracking is enabled for average CPU utilization at a 50% target with a
300-second instance warmup. A temporary 1% target did not cause an additional
instance to launch during the idle test; the policy was restored to 50%.
Automatic scale-out has not been verified. The ALB and two EC2 instances are
being kept for the live demo and may incur ongoing charges.

## S3-backed EC2 experiment

The EC2 instance uses Ubuntu 26.04, Python 3.14.4, Docker, `wasi-python` 0.1.8,
and Wasmtime 51.0.0. Activate the existing virtual environment, then run from
the project root. Copy the exact bucket name from the S3 console; do not include
the `raw/` or `results/` prefix in the bucket argument.

```bash
cd ~/cloud-wasm-project
source ~/wasi-venv/bin/activate
python scripts/run_file_experiment.py --s3-bucket <exact-bucket-name>
```

The runner downloads `raw/text_small.txt`, `raw/text_medium.txt`, and
`raw/text_large.txt` to temporary EC2 storage. It records each input download
time separately, runs five repetitions for each of three datasets and three
environments (45 trials), checks result hashes, then uploads:

- `results/file_processing_s3_results.csv`
- `results/file_processing_s3_transfer_results.csv`

Download those objects to the local `results/` directory to analyze and plot
them. Benchmark end-to-end measurements cover runtime launch and workload
execution; they exclude the separate S3 download and result-upload operations.
The recorded S3 download timings are one observation per dataset size, not
repeated-run averages.

## CloudWatch logging and monitoring (B7)

The file-processing runner writes timestamped application events to
`logs/file_processing.log` and the console. The `logs/` directory is ignored by
Git. The CloudWatch Agent is running on EC2; its log stream, CPU/memory
dashboard, and CPU alarm have been verified in the console. The alarm is
in the `OK` state after receiving CPU datapoints. The test run logged Native
Python and Docker results, then recorded a failure because `wasi-python` is not
installed in the EC2 project folder.

To reproduce the setup:

1. In IAM, attach the AWS-managed `CloudWatchAgentServerPolicy` to the
   `CloudWasmEc2S3Role` **instance role**. Do not attach it to the four
   read-only member users.
2. On the EC2 instance, from `~/cloud-wasm-project`, install and start the
   CloudWatch Agent:

   ```bash
   cd /tmp
   wget https://amazoncloudwatch-agent.s3.amazonaws.com/ubuntu/amd64/latest/amazon-cloudwatch-agent.deb
   sudo dpkg -i -E ./amazon-cloudwatch-agent.deb
   cd ~/cloud-wasm-project
   sudo /opt/aws/amazon-cloudwatch-agent/bin/amazon-cloudwatch-agent-ctl \
     -a fetch-config -m ec2 \
     -c file:/home/ubuntu/cloud-wasm-project/cloudwatch/amazon-cloudwatch-agent.json -s
   rm -f /tmp/amazon-cloudwatch-agent.deb
   ```

   The config sends application logs to `/cloud-wasm-project/application`
   (14-day retention) and memory/disk metrics to the `CWAgent` namespace every
   60 seconds. It uses the instance role; no static AWS credentials are needed.
3. Run the file-processing experiment on EC2 again. In CloudWatch Logs, verify
   that `/cloud-wasm-project/application` has a stream named for the instance
   and contains timestamped run events.
4. Create dashboard `CloudWasm-EC2-Overview` from
   `cloudwatch/dashboard.json`, replacing `REPLACE_WITH_INSTANCE_ID` with the
   EC2 instance ID. It displays EC2 CPU and CloudWatch Agent memory metrics.
5. Create alarm `CloudWasm-EC2-HighCPU` for that instance’s `AWS/EC2`
   `CPUUtilization`: threshold at or above 80% for one five-minute datapoint.
   This matches EC2 basic monitoring, which publishes default CPU metrics every
   five minutes; no detailed monitoring or notification topic is configured.
   The alarm can initially be `INSUFFICIENT_DATA` until a datapoint arrives.

## Results and interpretation

The current final report is
[`reports/final_report_phase2_2026-12-19.docx`](reports/final_report_phase2_2026-12-19.docx).
No instructor template was provided, so the final report uses a standard
academic structure. Review the content, citations, and course requirements
before submission.
The report covers local, EC2, and S3-backed results, setup notes, and remaining
rubric work. Important comparison limitations:

- Local and EC2 runs use different machines and Python versions; they are not a
  controlled same-machine comparison.
- Native Python, Docker, and WASI runtimes also differ in version.
- Small-workload end-to-end measurements can be dominated by process/runtime
  startup and cold-start outliers.
- S3 transfer measurements were taken once per size and should not be used to
  claim a stable throughput trend.

## Security and cost notes

- Keep the EC2 SSH rule restricted to **My IP**; never open port 22 to
  `0.0.0.0/0`.
- `cloud-wasm-ec2-sg` allows inbound SSH/TCP 22 from one IPv4 `/32`; outbound
  allows all IPv4 traffic to `0.0.0.0/0`. The exact source IP is intentionally
  omitted here. Redact it from screenshots before adding them to a public report.
- Do not commit `.pem` files, AWS credentials, or the local virtual environment.
- The EC2 instance was left running during the latest work at the operator's
  request. Stop it when no longer needed; EBS storage can still incur charges
  while the instance is stopped. AWS credits are not a hard spending cap.
- The B6 ALB and two-instance Auto Scaling group are retained for the live demo
  at the operator's request and may incur ongoing charges. After the demo,
  delete the ALB and Auto Scaling group (and its target group) rather than
  stopping individual instances, which the group may replace.
- The EC2 benchmark uses a role with temporary credentials. Four IAM user
  identities have the scoped read-only policy attached directly; they have no
  console passwords or access keys.
- Retain AWS console evidence for the VPC, route tables, S3 endpoint
  associations, and security-group rules before final submission.
