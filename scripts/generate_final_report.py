from datetime import date
from pathlib import Path

from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor


PROJECT_DIR = Path(__file__).resolve().parent.parent
REPORTS_DIR = PROJECT_DIR / "reports"
REPORT_DATE = date.today()
OUTPUT_FILE = REPORTS_DIR / f"final_report_draft_{REPORT_DATE.isoformat()}.docx"


def shade_cell(cell, fill):
    properties = cell._tc.get_or_add_tcPr()
    shading = OxmlElement("w:shd")
    shading.set(qn("w:fill"), fill)
    properties.append(shading)


def add_table(document, headers, rows, widths=None):
    table = document.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"
    table.autofit = False

    for index, header in enumerate(headers):
        cell = table.rows[0].cells[index]
        cell.text = header
        shade_cell(cell, "1F4E78")
        for run in cell.paragraphs[0].runs:
            run.bold = True
            run.font.color.rgb = RGBColor(255, 255, 255)
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER

    for row_index, row in enumerate(rows):
        cells = table.add_row().cells
        for column_index, value in enumerate(row):
            cells[column_index].text = str(value)
            cells[column_index].vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            if row_index % 2:
                shade_cell(cells[column_index], "EAF1F8")

    if widths:
        for row in table.rows:
            for index, width in enumerate(widths):
                row.cells[index].width = Inches(width)

    document.add_paragraph().paragraph_format.space_after = Pt(0)
    return table


def add_bullets(document, items):
    for item in items:
        paragraph = document.add_paragraph(style="List Bullet")
        paragraph.paragraph_format.space_after = Pt(3)
        paragraph.add_run(item)


def add_figure(document, caption, filename, width=6.2):
    image = REPORTS_DIR / filename
    if not image.is_file():
        document.add_paragraph(f"Figure unavailable: {filename}")
        return

    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.add_run().add_picture(str(image), width=Inches(width))
    caption_paragraph = document.add_paragraph(caption, style="Caption")
    caption_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER


def add_code(document, command):
    paragraph = document.add_paragraph()
    paragraph.paragraph_format.left_indent = Inches(0.25)
    paragraph.paragraph_format.space_after = Pt(2)
    run = paragraph.add_run(command)
    run.font.name = "Consolas"
    run.font.size = Pt(8.5)


def configure_document(document):
    section = document.sections[0]
    section.top_margin = Inches(0.7)
    section.bottom_margin = Inches(0.7)
    section.left_margin = Inches(0.8)
    section.right_margin = Inches(0.8)

    normal = document.styles["Normal"]
    normal.font.name = "Aptos"
    normal.font.size = Pt(10)
    normal.font.color.rgb = RGBColor(40, 50, 60)
    normal.paragraph_format.space_after = Pt(6)

    for style_name, size in (("Title", 25), ("Heading 1", 16), ("Heading 2", 12)):
        style = document.styles[style_name]
        style.font.name = "Aptos Display"
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = RGBColor(31, 78, 121)

    header = section.header.paragraphs[0]
    header.text = "CS489 Cloud Computing | Final report draft"
    header.style = document.styles["Caption"]
    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    footer.add_run(f"Draft | {REPORT_DATE.isoformat()}")


def build_document():
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    document = Document()
    configure_document(document)

    title = document.add_paragraph(style="Title")
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title.add_run("WebAssembly Versus Containers for Serverless Functions at the Edge")

    subtitle = document.add_paragraph()
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle.add_run(
        "A comparative evaluation of native Python, Docker, and WebAssembly/WASI"
    ).bold = True
    for line in (
        "CS489 Cloud Computing",
        "Team: Ahmed Tamer, Alhussein Ahmed, Yahia Ahmed, Youssef Nasser",
        "Repository: https://github.com/AhmedTH250105/Cloud-Computing-Project",
        f"Draft prepared {REPORT_DATE.strftime('%d %B %Y')}",
    ):
        paragraph = document.add_paragraph()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph.add_run(line)

    warning = document.add_paragraph()
    warning.alignment = WD_ALIGN_PARAGRAPH.CENTER
    warning.add_run(
        "DRAFT: prepared in a standard academic format because no instructor "
        "template was provided. Review facts, citations, and course requirements "
        "before submission."
    ).bold = True
    warning.runs[0].font.color.rgb = RGBColor(156, 0, 6)
    document.add_page_break()

    document.add_heading("Abstract", level=1)
    document.add_paragraph(
        "This project evaluates native Python, Docker containers, and "
        "WebAssembly/WASI as execution environments for serverless-style workloads. "
        "The prototype implements Hello World, Mandelbrot generation, matrix "
        "multiplication, and text-file processing. Experiments measure function "
        "execution time and process/runtime end-to-end time, and compare outputs "
        "using hashes. File processing was run locally and on AWS EC2; an additional "
        "EC2 workflow reads input objects from Amazon S3 using an instance role and "
        "writes benchmark results back to S3. In the S3-backed run, five repetitions "
        "were completed for three file sizes and three environments. Result hashes "
        "matched across environments. WebAssembly was slower than Docker for both "
        "function and end-to-end means at all three tested file sizes in this "
        "configuration. S3 download time was measured separately from workload "
        "timing and only once per file size, so those transfer observations are "
        "not treated as stable throughput estimates."
    )
    document.add_paragraph(
        "Keywords: WebAssembly, WASI, Wasmtime, Docker, serverless, EC2, S3, "
        "benchmarking, cloud-edge computing"
    )

    document.add_heading("1. Introduction", level=1)
    document.add_paragraph(
        "Function-as-a-Service and edge workloads are often short-lived, making "
        "runtime startup and packaging overhead relevant alongside the time spent "
        "performing useful work. Containers are a widely used baseline, while "
        "WebAssembly offers a portable sandbox and a different runtime model. "
        "Neither approach is expected to be universally faster: cold-start, "
        "steady-state execution, I/O, runtime choice, and workload shape can change "
        "the result."
    )
    document.add_heading("1.1 Problem and objectives", level=2)
    document.add_paragraph(
        "The problem addressed is that developers choosing a serverless execution "
        "runtime face a trade-off between container startup/packaging overhead and "
        "the portability and lightweight sandbox model offered by WebAssembly. "
        "For Python workloads, it is unclear whether Wasmtime/WASI reduces "
        "launch-to-completion latency relative to Docker once interpreter and "
        "workload costs are included. This project tests that question on a real "
        "EC2 host and records S3 input transfer separately."
    )
    add_bullets(document, [
        "Implement four deterministic workloads in native Python, Docker, and WASI.",
        "Measure function time separately from process/runtime end-to-end time.",
        "Run file processing on a real EC2 instance and verify outputs across environments.",
        "Integrate S3 input/output with an EC2 IAM role and measure input transfer separately.",
        "Compare WebAssembly against Docker without assuming that any observed advantage generalizes to other hosts or workloads.",
    ])
    document.add_heading("1.2 Proposed improvement over the baseline", level=2)
    document.add_paragraph(
        "The proposed approach is to add a Wasmtime/WASI execution option alongside "
        "the Docker baseline and use workload-aware measurements to guide runtime "
        "selection. The hypothesis, motivated by prior studies of Wasm startup and "
        "artifact-size benefits [1, 3], is that WASI may suit short-lived functions "
        "when launch overhead dominates, while Docker may remain preferable for "
        "compute-heavy work. This prototype does not implement an automatic "
        "scheduler or claim a speedup. It contributes a reproducible multi-workload "
        "comparison and an S3-backed experiment path; the measured Python "
        "file-processing results do not show a WASI latency improvement over Docker "
        "on the tested EC2 configuration."
    )

    document.add_heading("2. Related work", level=1)
    document.add_paragraph(
        "Kjorveziroski and Filiposka compared WebAssembly and container-based "
        "serverless execution, including multiple Wasm runtimes and cold-start and "
        "execution-time behavior. Their results describe workload-dependent "
        "trade-offs rather than a universal Wasm speedup [1]. Kakati and Brorsson "
        "studied Wasm startup and execution across x86-64, ARM64, and embedded "
        "architectures, showing why runtime and hardware context must be reported "
        "in cross-environment comparisons [2]."
    )
    document.add_paragraph(
        "Kang et al. proposed HybridServe, which selects between WebAssembly and "
        "containers to combine fast Wasm cold starts with container execution "
        "performance; their evaluation reports a cold-start/runtime trade-off [3]. "
        "Marcelino et al.'s 2025 arXiv preprint benchmarks interpreted and "
        "ahead-of-time compiled Wasm for serverless workloads, reporting that "
        "execution mode and I/O can materially change the result [4]. The latter "
        "is a preprint and is not treated as peer-reviewed evidence here."
    )
    document.add_paragraph(
        "This project differs in scope: it uses Python workloads, compares a "
        "WASI-hosted Python interpreter with native Python and a Docker image, "
        "and runs a reproducible file-processing workflow on one AWS EC2 instance "
        "with S3-backed inputs and outputs. The measurements are a small project "
        "prototype, not a production FaaS platform evaluation."
    )

    document.add_heading("3. System design and prototype", level=1)
    document.add_paragraph(
        "The prototype provides native, containerized, and WebAssembly/WASI "
        "execution paths for four workloads: Hello World; a 300 x 300 Mandelbrot "
        "calculation with 100 maximum iterations; deterministic matrix multiplication "
        "at 20 x 20, 50 x 50, and 100 x 100; and text processing at 100 KiB, 1 MiB, "
        "and 5 MiB. The file-processing task counts lines, words, and characters "
        "and computes content and result hashes."
    )
    document.add_heading("3.1 AWS architecture", level=2)
    document.add_paragraph(
        "The deployment is in eu-north-1 (Europe/Stockholm). It uses the custom "
        "VPC cloud-wasm-vpc (10.0.0.0/16), public and private subnets in "
        "eu-north-1a and eu-north-1b, an Internet Gateway, an S3 Gateway Endpoint, "
        "a benchmark EC2 instance, an internet-facing Application Load Balancer, "
        "a two-AZ private Auto Scaling group, encrypted gp3 EBS, and a private S3 "
        "bucket. The B6 group has two healthy targets; its CPU target-tracking "
        "policy is configured, but automatic scale-out was not tested. "
        "The public subnet CIDRs are 10.0.0.0/20 and 10.0.16.0/20; private subnet "
        "CIDRs are 10.0.128.0/20 and 10.0.144.0/20. The S3 endpoint is associated "
        "with cloud-wasm-rtb-private1-eu-north-1a and "
        "cloud-wasm-rtb-private2-eu-north-1b. The EC2 benchmark is in the public "
        "subnet, whose route table is not associated with the endpoint, so its "
        "S3 API traffic uses the public route through the Internet Gateway. The "
        "B6 instances use the private subnets and do not require a NAT Gateway. "
        "The benchmark EC2 instance uses the CloudWasmEc2S3Role instance profile; "
        "no long-lived AWS access key is used by the benchmark."
    )
    add_figure(
        document,
        "Figure 1. Deployed AWS footprint. Subnet CIDRs, route entries, S3 endpoint associations, and B6 target health were verified in the AWS console.",
        "aws_architecture.png",
        width=6.3,
    )
    document.add_heading("3.2 AWS resources and security", level=2)
    add_table(document, ["Resource", "Configuration"], [
        ("Region / VPC", "eu-north-1; cloud-wasm-vpc, vpc-00b14d030faf1ff32; 10.0.0.0/16."),
        ("Availability Zones", "eu-north-1a and eu-north-1b; two public and two private subnets."),
        ("EC2", "cloud-wasm-benchmark-ec2; c7i-flex.large; Ubuntu 26.04; AMI ami-040bf97b1644734d8; 2 vCPU and 4 GiB RAM."),
        ("Instance placement", "eu-north-1a; subnet subnet-0463ef46b5e7c0b79."),
        ("SSH / key pair", "cloud-wasm-ec2-key; inbound TCP/22 restricted to My IP; no HTTP/HTTPS ingress."),
        ("EBS", "Benchmark root: 12 GiB encrypted gp3, AWS-managed aws/ebs key. B6 instance roots: 8 GiB encrypted gp3."),
        ("S3", "Private bucket; raw/, processed/, and results/ prefixes; Block Public Access, versioning, SSE-S3; Standard storage for active benchmark/analysis data."),
        ("IAM", "CloudWasmEc2S3Role grants scoped raw input reads and results writes using temporary instance-profile credentials. Four IAM users (ahmed-tamer, alhussein-ahmed, yahia-ahmed, youssef-nasser) were created and verified, each with CloudWasmProjectMemberReadOnly attached directly. No user passwords or access keys were created."),
        ("S3 Gateway Endpoint", "Associated with cloud-wasm-rtb-private1-eu-north-1a and cloud-wasm-rtb-private2-eu-north-1b; the B6 demo service does not use S3."),
        ("B6 load balancer", "Internet-facing cloud-wasm-b6-alb in both public subnets; HTTP:80 forwards to cloud-wasm-b6-targets on HTTP:8080; /health checks passed for both targets."),
        ("B6 Auto Scaling group", "cloud-wasm-b6-asg launches t3.micro Ubuntu instances in the two private subnets; minimum/desired/maximum 2/2/3. Average CPU target tracking is set to 50% with 300-second warmup; scale-out was not verified."),
        ("B6 bootstrap and security", "scripts/b6_asg_user_data.sh starts a dependency-free Python service as a systemd unit. App ingress on TCP/8080 is restricted to the ALB security group; no SSH key or NAT Gateway is used."),
        ("CloudWatch", "B7 application log stream, CPU/memory dashboard, and CPU alarm are deployed; the alarm was verified OK."),
        ("Network egress", "Benchmark EC2 S3 API traffic uses the Internet Gateway; B6 private instances have no NAT route."),
        ("Route entries", "Public table: 0.0.0.0/0 to the Internet Gateway and 10.0.0.0/16 local. Each private table: S3 prefix list pl-c3aa4faa -> vpce-048093f3c45fe36be and 10.0.0.0/16 local; no NAT/default internet route."),
        ("Security group", "cloud-wasm-ec2-sg permits inbound SSH/TCP 22 from a single IPv4 /32 and outbound all IPv4 traffic to 0.0.0.0/0. Exact source IP omitted."),
    ], [1.35, 5.55])
    document.add_paragraph(
        "The c7i-flex.large instance was selected after the WASI workload was "
        "OOM-killed on a smaller t3.small instance; 4 GiB RAM resolved the observed "
        "failure. Benchmark runtime software was installed manually; the B6 "
        "user-data script only bootstraps the demo HTTP service and does not "
        "reproduce the benchmark EC2 setup. Retain redacted console screenshots as "
        "evidence for the verified VPC, endpoint routes, and security-group rules. Four rubric-required IAM "
        "users were created with the scoped read-only S3 policy and no long-lived "
        "user credentials."
    )

    document.add_heading("4. Experimental method", level=1)
    document.add_heading("4.1 Execution environments", level=2)
    add_table(document, ["Environment", "Configuration"], [
        ("Native Python", "Host interpreter; Windows local runs use Python 3.13; EC2 host Python 3.14.4."),
        ("Docker", "hello-world-docker image based on python:3.13-slim."),
        ("WebAssembly", "wasi-python 0.1.8 using Wasmtime 51.0.0 on EC2; the local WASI interpreter was observed as CPython 3.15."),
    ], [1.5, 5.8])
    document.add_heading("4.2 Metrics and procedure", level=2)
    add_bullets(document, [
        "Function execution time is measured inside each benchmark around its core workload.",
        "End-to-end time measures launching the environment and running the process; it includes runtime/process startup.",
        "Each file dataset/environment combination is run five times. The S3-backed run therefore contains 45 workload trials.",
        "Result SHA-256 values are compared across native, Docker, and WebAssembly before results are accepted.",
        "In S3 mode, the runner downloads each input once to temporary EC2 storage before timing the workload trials. S3 download time is recorded separately; it is excluded from the function and end-to-end metrics. Result-upload time is also outside those metrics.",
        "Local, EC2, and S3-backed data are analyzed separately; local and cloud hosts are not treated as a controlled same-machine comparison.",
    ])

    document.add_heading("5. Results", level=1)
    document.add_paragraph(
        "All benchmark trials included in the reported local, EC2, and S3-backed "
        "datasets completed successfully and produced matching result hashes "
        "across the three environments. Tables report means from five repetitions "
        "unless otherwise stated. The S3-backed run is the primary cloud comparison "
        "because it reads the input objects from S3 and uploads its result CSVs "
        "back to S3."
    )
    document.add_heading("5.1 S3-backed EC2 file-processing results", level=2)
    add_table(document, [
        "Dataset",
        "Native function",
        "Docker function",
        "WASI function",
        "Native E2E",
        "Docker E2E",
        "WASI E2E",
        "WASI vs Docker function",
    ], [
        ("100 KiB", "0.887", "1.019", "4.298", "21.939", "454.631", "711.775", "4.22x slower"),
        ("1 MiB", "9.240", "10.323", "27.137", "30.012", "348.841", "513.436", "2.63x slower"),
        ("5 MiB", "47.863", "51.349", "112.554", "69.726", "388.117", "601.383", "2.19x slower"),
    ], [0.65, 0.72, 0.72, 0.72, 0.72, 0.72, 0.72, 1.3])
    document.add_paragraph(
        "Function and end-to-end values are milliseconds. Relative to Docker, WASI "
        "function means were 322.0%, 162.9%, and 119.2% higher for the 100 KiB, "
        "1 MiB, and 5 MiB files, respectively. WASI end-to-end means were 56.6%, "
        "47.2%, and 54.9% higher. Thus, for these interpreter-based Python "
        "workloads on this EC2 setup, WASI did not outperform the Docker baseline."
    )
    add_figure(
        document,
        "Figure 2. S3-backed EC2 file-processing function execution time; points show means and error bars show +/- one sample standard deviation.",
        "file_processing_s3_function_execution.png",
    )
    add_figure(
        document,
        "Figure 3. S3-backed EC2 runtime end-to-end time; S3 transfer is reported separately.",
        "file_processing_s3_end_to_end.png",
    )

    document.add_heading("5.2 S3 input-transfer observations", level=2)
    add_table(document, [
        "Dataset",
        "Size (bytes)",
        "Observed S3 download time (ms)",
        "Number of downloads",
    ], [
        ("Small", "102,400", "158.444", "1"),
        ("Medium", "1,048,576", "151.428", "1"),
        ("Large", "5,242,880", "73.449", "1"),
    ], [1.2, 1.5, 2.6, 1.5])
    document.add_paragraph(
        "Transfer times are single observations, not averages. The lower observed "
        "time for the largest object is not evidence that larger objects transfer "
        "faster; repeated randomized trials and network controls are required for "
        "a throughput conclusion. The values are kept separate from runtime "
        "benchmarks because S3 downloads occurred before the timed trials."
    )

    document.add_heading("5.3 Other workload results", level=2)
    document.add_paragraph(
        "The Mandelbrot workload returned 1,129,616 in all environments. Mean "
        "function and end-to-end times were:"
    )
    add_table(document, [
        "Environment",
        "Function (ms)",
        "End-to-end (ms)",
        "Runs",
    ], [
        ("Native Python", "269.014", "346.472", "10"),
        ("Docker", "281.603", "733.954", "10"),
        ("WebAssembly", "641.256", "2,335.103", "10"),
    ], [1.5, 1.7, 2.0, 1.0])
    document.add_paragraph(
        "Matrix multiplication SHA-256 outputs matched across all environments. "
        "Mean function times (native / Docker / WASI) were 0.720 / 0.752 / 1.267 ms "
        "for 20 x 20, 10.667 / 10.154 / 18.534 ms for 50 x 50, and "
        "83.357 / 78.495 / 153.905 ms for 100 x 100."
    )
    document.add_paragraph(
        "The latest local file-processing run had mean function times (native / "
        "Docker / WASI) of 2.113 / 2.268 / 5.494 ms for 100 KiB, 16.360 / 16.090 / "
        "38.618 ms for 1 MiB, and 87.951 / 76.790 / 182.592 ms for 5 MiB. A separate "
        "EC2 file run before S3 integration had corresponding means of 0.852 / "
        "0.828 / 2.677 ms, 8.429 / 9.960 / 22.536 ms, and 46.744 / 51.820 / "
        "110.874 ms. These are separate runs and configurations."
    )

    document.add_heading("6. Discussion", level=1)
    document.add_paragraph(
        "The S3-backed EC2 results show a consistent trade-off for this prototype: "
        "native Python and Docker have lower measured function time than the "
        "WASI-hosted Python interpreter, and Docker has lower end-to-end time than "
        "WASI for all three file sizes. This aligns with literature that finds "
        "runtime and workload-dependent Wasm/container trade-offs [1, 3]. The "
        "experiment does not test ahead-of-time compiled application modules, so "
        "it should not be generalized to all Wasm runtimes or deployment models."
    )
    document.add_paragraph(
        "S3 integration demonstrates role-based cloud storage access and a "
        "reproducible input/result path. The file-processing code downloads objects "
        "to temporary EC2 storage before execution rather than streaming S3 bytes "
        "through each runtime. Consequently, the reported end-to-end runtime does "
        "not represent a full request path that includes S3 transfer."
    )
    document.add_heading("6.1 Limitations and validity threats", level=2)
    add_bullets(document, [
        "Only five repetitions were used for each file dataset/environment; S3 input transfer was sampled once per size.",
        "The local Windows machine and EC2 instance differ in hardware and operating system. They are not a controlled comparison.",
        "Python versions differ across native, Docker, and WASI environments; runtime/interpreter versions can affect timings.",
        "The results cover four small workloads and one benchmark EC2 instance type. The B6 ALB and Auto Scaling group were deployed, but sustained-load scaling and multi-AZ failover were not tested; no managed FaaS service was evaluated.",
        "CPU utilization and memory consumption were not recorded as benchmark metrics.",
        "End-to-end time includes process/runtime launch but excludes S3 staging and results upload in S3 mode.",
        "The EC2 environment was configured manually; no checked-in user-data/bootstrap script currently reproduces the full setup.",
    ])

    document.add_heading("7. Security, operations, and reproducibility", level=1)
    document.add_paragraph(
        "The bucket is private with Block Public Access, versioning, and SSE-S3 "
        "encryption configured. An EC2 instance profile provides temporary "
        "credentials; the runner uses the role to read raw inputs and write result "
        "objects. No AWS keys are embedded in source code. Benchmark EC2 SSH is "
        "restricted to the current operator IP. The B6 public ALB exposes HTTP:80; "
        "its instances accept HTTP:8080 only from the ALB security group. The "
        "benchmark instance, ALB, and B6 instances may incur charges while active. "
        "After the demo, delete the ALB and Auto Scaling group and stop the "
        "benchmark instance; EBS storage may continue to incur charges while stopped."
    )
    document.add_paragraph(
        "A fresh clone of public main at commit 59d2975 was tested on Python 3.13. "
        "Requirements and wasi-python installed, input generators and the Docker "
        "build completed, and the Mandelbrot, matrix, and file-processing runners "
        "passed across Native, Docker, and WebAssembly."
    )
    document.add_heading("7.1 Reproduction commands", level=2)
    document.add_paragraph("Local setup and experiment commands (Windows PowerShell):")
    for command in (
        r".\venv\Scripts\Activate.ps1",
        "python -m pip install -r requirements.txt",
        "python scripts\\generate_matrix_data.py",
        "python scripts\\generate_file_data.py",
        "docker build -t hello-world-docker -f docker\\Dockerfile .",
        "python scripts\\benchmark_runner.py",
        "python scripts\\run_matrix_experiment.py",
        "python scripts\\run_file_experiment.py",
        "python scripts\\analyze_results.py",
        "python scripts\\analyze_matrix_results.py",
        "python scripts\\analyze_file_results.py",
    ):
        add_code(document, command)
    document.add_paragraph("S3-backed file experiment (Ubuntu EC2):")
    for command in (
        "cd ~/cloud-wasm-project",
        "source ~/wasi-venv/bin/activate",
        "python scripts/run_file_experiment.py --s3-bucket <exact-bucket-name>",
    ):
        add_code(document, command)
    document.add_paragraph(
        "The exact S3 bucket name must be copied from the S3 console. The local "
        "analyzer can read the downloaded S3 results with:"
    )
    add_code(
        document,
        "python scripts\\analyze_file_results.py results\\file_processing_s3_results.csv",
    )

    document.add_heading("8. Conclusion and future work", level=1)
    document.add_paragraph(
        "The project delivers a working native/Docker/WASI benchmark prototype, "
        "runs file processing on AWS EC2, and integrates S3 inputs and outputs "
        "through a least-privilege instance role. Hash validation indicates the "
        "three environments computed equivalent outputs for the tested datasets. "
        "In the S3-backed EC2 experiment, WASI was slower than Docker in both "
        "function and end-to-end means, so this configuration does not support a "
        "claim of a WASI latency improvement. The separate B6 ALB and two-AZ "
        "Auto Scaling deployment routes traffic to two healthy targets; the "
        "configured CPU scaling policy was not load-tested."
    )
    add_bullets(document, [
        "Repeat S3 transfers and benchmark runs with randomized order and report confidence intervals.",
        "Separate cold-start from warm-run measurements and record CPU and memory use.",
        "Use an explicitly controlled Python/WASI build and document all interpreter versions.",
        "Retain console evidence for the verified VPC and endpoint associations; automate EC2 setup.",
        "A future test could exercise B6 target tracking under controlled load and test multi-AZ failover; the current report does not claim either behavior was validated.",
        "Before submission, proofread the report and verify the team, repository, citations, numerical tables, and current deployment details.",
    ])

    document.add_heading("References", level=1)
    references = [
        "[1] V. Kjorveziroski and S. Filiposka, “WebAssembly as an Enabler for Next Generation Serverless Computing,” Journal of Grid Computing, vol. 21, no. 3, Article 34, 2023. doi: 10.1007/s10723-023-09669-8.",
        "[2] S. Kakati and M. Brorsson, “A Cross-Architecture Evaluation of WebAssembly in the Cloud-Edge Continuum,” in Proc. 2024 IEEE 24th International Symposium on Cluster, Cloud and Internet Computing (CCGrid), pp. 337–346, 2024. doi: 10.1109/CCGrid59990.2024.00046.",
        "[3] S. Kang, M. Song, T. Kim, S. Lee, J. Han, H. Kim, and K. Lee, “HybridServe: Adaptive WebAssembly-Container Runtime Selection for Edge Serverless Computing,” in Proc. 11th International Workshop on Serverless Computing (WoSC ’25), pp. 1–6, 2025. doi: 10.1145/3774899.3775011.",
        "[4] C. Marcelino, N. Krennmair, T. Pusztai, and S. Nastic, “Lumos: Performance Characterization of WebAssembly as a Serverless Runtime in the Edge-Cloud Continuum,” arXiv:2510.05118, 2025. Preprint; not peer reviewed. https://arxiv.org/abs/2510.05118.",
    ]
    for reference in references:
        paragraph = document.add_paragraph()
        paragraph.paragraph_format.left_indent = Inches(0.25)
        paragraph.paragraph_format.first_line_indent = Inches(-0.25)
        paragraph.add_run(reference)

    document.save(OUTPUT_FILE)
    print(f"Saved {OUTPUT_FILE}")


if __name__ == "__main__":
    build_document()
