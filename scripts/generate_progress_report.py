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
STATUS_DATE = date.today()
OUTPUT_FILE = REPORTS_DIR / f"project_progress_{STATUS_DATE.isoformat()}.docx"
CHARTS = (
    ("Mandelbrot: function execution", "mandelbrot_function_execution.png"),
    ("Mandelbrot: end-to-end execution", "mandelbrot_end_to_end.png"),
    ("Matrix multiplication: function execution", "matrix_function_execution.png"),
    ("Matrix multiplication: end-to-end execution", "matrix_end_to_end.png"),
    ("File processing, local: function execution", "file_function_execution.png"),
    ("File processing, local: end-to-end execution", "file_end_to_end.png"),
    ("File processing, EC2: function execution", "file_processing_ec2_function_execution.png"),
    ("File processing, EC2: end-to-end execution", "file_processing_ec2_end_to_end.png"),
    ("File processing, S3-backed EC2: function execution", "file_processing_s3_function_execution.png"),
    ("File processing, S3-backed EC2: end-to-end execution", "file_processing_s3_end_to_end.png"),
)


def shade_cell(cell, fill):
    properties = cell._tc.get_or_add_tcPr()
    shading = OxmlElement("w:shd")
    shading.set(qn("w:fill"), fill)
    properties.append(shading)


def set_cell_text(cell, text, bold=False, color=None):
    cell.text = ""
    paragraph = cell.paragraphs[0]
    paragraph.paragraph_format.space_after = Pt(0)
    run = paragraph.add_run(str(text))
    run.bold = bold
    if color:
        run.font.color.rgb = RGBColor(*color)
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER


def add_table(document, headers, rows, widths=None):
    table = document.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"
    table.autofit = False

    for index, header in enumerate(headers):
        cell = table.rows[0].cells[index]
        set_cell_text(cell, header, bold=True, color=(255, 255, 255))
        shade_cell(cell, "1F4E78")

    for row_index, row in enumerate(rows):
        cells = table.add_row().cells
        for column_index, value in enumerate(row):
            set_cell_text(cells[column_index], value)
            if row_index % 2 == 1:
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


def add_chart(document, caption, filename):
    chart_file = REPORTS_DIR / filename
    if not chart_file.is_file():
        document.add_paragraph(f"Chart not found at generation time: {filename}")
        return

    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.add_run().add_picture(str(chart_file), width=Inches(6.25))
    caption_paragraph = document.add_paragraph(caption, style="Caption")
    caption_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER


def add_page_number(paragraph):
    paragraph.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    paragraph.add_run("Page ")
    field = OxmlElement("w:fldSimple")
    field.set(qn("w:instr"), "PAGE")
    paragraph._p.append(field)


def configure_document(document):
    section = document.sections[0]
    section.top_margin = Inches(0.65)
    section.bottom_margin = Inches(0.65)
    section.left_margin = Inches(0.75)
    section.right_margin = Inches(0.75)

    normal = document.styles["Normal"]
    normal.font.name = "Aptos"
    normal.font.size = Pt(9.5)
    normal.font.color.rgb = RGBColor(40, 50, 60)
    normal.paragraph_format.space_after = Pt(5)

    for style_name, size, color in (
        ("Title", 25, (31, 78, 121)),
        ("Heading 1", 17, (31, 78, 121)),
        ("Heading 2", 12, (46, 116, 181)),
    ):
        style = document.styles[style_name]
        style.font.name = "Aptos Display"
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = RGBColor(*color)

    header = section.header.paragraphs[0]
    header.text = "CS489 Cloud Computing | Phase 2 progress record"
    header.style = document.styles["Caption"]
    footer = section.footer.paragraphs[0]
    footer.add_run(f"Project progress snapshot | {STATUS_DATE.strftime('%d %B %Y')}    ")
    add_page_number(footer)


def build_document():
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    document = Document()
    configure_document(document)

    title = document.add_paragraph(style="Title")
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title.add_run("Project Progress and Experiment Record")

    subtitle = document.add_paragraph()
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle.add_run(
        "WebAssembly Versus Containers for Serverless Functions at the Edge"
    ).bold = True
    date_paragraph = document.add_paragraph()
    date_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    date_paragraph.add_run(f"Status as of {STATUS_DATE.strftime('%d %B %Y')}")
    team_paragraph = document.add_paragraph()
    team_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    team_paragraph.add_run(
        "Team: Ahmed Tamer, Alhussein Ahmed, Yahia Ahmed, Youssef Nasser"
    )
    repository_paragraph = document.add_paragraph()
    repository_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    repository_paragraph.add_run(
        "Repository: https://github.com/AhmedTH250105/Cloud-Computing-Project"
    )

    document.add_heading("Executive summary", level=1)
    document.add_paragraph(
        "The local prototype now contains native Python, Docker, and "
        "WebAssembly/WASI implementations for Hello World, Mandelbrot, matrix "
        "multiplication, and text-file processing. In addition to local and EC2 "
        "runs, the file-processing workflow now reads inputs from a private S3 "
        "bucket through the EC2 instance role, records S3 download time separately, "
        "and uploads benchmark results back to S3. All three S3-backed environments "
        "produced matching result hashes."
    )
    document.add_paragraph(
        "A fresh clone of public main at commit 59d2975 was set up on Python "
        "3.13; deterministic input generation, Docker image build, and the "
        "Mandelbrot, matrix, and file-processing runners passed across Native, "
        "Docker, and WebAssembly."
    )
    document.add_paragraph(
        "The EC2 compute requirement has substantive evidence: the workload ran "
        "on an Ubuntu instance. The account is on the AWS Free Plan with $100 in "
        "credits; credits are not a hard spending cap. The benchmark instance, B6 "
        "internet-facing load balancer, and two-instance Auto Scaling group are "
        "being retained for the live demo, so charges may continue until they are "
        "stopped or removed. B6 CPU target tracking is configured, but scale-out "
        "was not tested."
    )

    document.add_heading("Project objective and comparison method", level=1)
    document.add_paragraph(
        "The study compares Docker containers (baseline) with WebAssembly using "
        "Wasmtime and a Python interpreter built for WASI. Native Python is also "
        "measured as a reference. Each environment must produce matching workload "
        "outputs before timings are compared."
    )
    add_bullets(document, [
        "Function execution time measures the work timed inside the benchmark.",
        "End-to-end time measures launching the environment and running the "
        "benchmark; it includes process/runtime startup and is reported separately.",
        "Raw repetition-level results are preserved in CSV files. Summary charts "
        "show means with plus/minus one sample standard deviation.",
        "Local and EC2 measurements are separate datasets, not a controlled "
        "same-machine comparison.",
    ])

    document.add_heading("Completed local benchmarks", level=1)
    document.add_heading("Hello World", level=2)
    add_table(document, ["Environment", "Reported average (ms)", "Notes"], [
        ("Native Python", "72.078", "Startup dominates this tiny workload."),
        ("Docker", "718.237", "Includes a large first-run outlier (3545.995 ms)."),
        ("WebAssembly", "1749.615", "Runtime startup dominates."),
    ], [1.5, 1.5, 4.0])

    document.add_heading("Mandelbrot (300 x 300, max 100 iterations)", level=2)
    add_table(document, [
        "Environment",
        "Mean function (ms)",
        "Mean end-to-end (ms)",
        "Runs",
    ], [
        ("Native Python", "269.014", "346.472", "10"),
        ("Docker", "281.603", "733.954", "10"),
        ("WebAssembly", "641.256", "2335.103", "10"),
    ], [1.55, 1.55, 1.75, 0.7])
    document.add_paragraph(
        "All environments returned the same Mandelbrot result (1,129,616). "
        "The first native function-time observation was retained; it raises the "
        "mean and standard deviation."
    )

    document.add_heading("Matrix multiplication", level=2)
    add_table(document, [
        "Matrix size",
        "Native function (ms)",
        "Docker function (ms)",
        "WASI function (ms)",
        "Runs/environment",
    ], [
        ("20 x 20", "0.720", "0.752", "1.267", "5"),
        ("50 x 50", "10.667", "10.154", "18.534", "5"),
        ("100 x 100", "83.357", "78.495", "153.905", "5"),
    ], [1.1, 1.4, 1.4, 1.35, 1.25])
    document.add_paragraph(
        "Inputs are deterministic seeded matrices stored as JSON, with generator "
        "metadata. SHA-256 hashes of matrix outputs matched across all environments "
        "for every size."
    )

    document.add_heading("Text-file processing (local)", level=2)
    add_table(document, [
        "Dataset",
        "Size",
        "Native function (ms)",
        "Docker function (ms)",
        "WASI function (ms)",
    ], [
        ("Small", "100 KiB", "2.113", "2.268", "5.494"),
        ("Medium", "1 MiB", "16.360", "16.090", "38.618"),
        ("Large", "5 MiB", "87.951", "76.790", "182.592"),
    ], [1.0, 0.9, 1.55, 1.5, 1.5])
    document.add_paragraph(
        "The benchmark counts lines, words, and characters and calculates content "
        "and result hashes. Inputs are deterministic text files with exact byte sizes."
    )

    document.add_heading("EC2 deployment and cloud experiment", level=1)
    add_table(document, ["Setting", "Recorded configuration"], [
        ("AWS Region", "Europe (Stockholm), eu-north-1"),
        ("Network", "Custom cloud-wasm-vpc (vpc-00b14d030faf1ff32), 10.0.0.0/16. "
         "eu-north-1a: public 10.0.0.0/20, private 10.0.128.0/20; "
         "eu-north-1b: public 10.0.16.0/20, private 10.0.144.0/20. Public "
         "subnets use cloud-wasm-rtb-public; the S3 endpoint is associated with "
         "cloud-wasm-rtb-private1-eu-north-1a and "
         "cloud-wasm-rtb-private2-eu-north-1b. EC2 S3 traffic uses the public "
         "route through the Internet Gateway because its route table is not "
         "associated with the endpoint. No NAT gateway."),
        ("Route entries", "Public: 0.0.0.0/0 to the Internet Gateway and 10.0.0.0/16 local. Each private route table: Active S3 prefix-list route pl-c3aa4faa -> vpce-048093f3c45fe36be and 10.0.0.0/16 local; no NAT/default internet route."),
        ("EC2 security group", "cloud-wasm-ec2-sg allows inbound SSH/TCP 22 from one IPv4 /32 and outbound all IPv4 traffic to 0.0.0.0/0. The source IP is omitted from this report."),
        ("Instance", "cloud-wasm-benchmark-ec2; c7i-flex.large; Ubuntu 26.04 LTS; "
         "2 vCPU and 4 GiB RAM."),
        ("Instance choice / AMI", "c7i-flex.large was selected after WASI was OOM-killed "
         "on t3.small; 4 GiB RAM resolved the failure. AMI: ami-040bf97b1644734d8."),
        ("Instance placement", "Availability Zone eu-north-1a; subnet "
         "subnet-0463ef46b5e7c0b79."),
        ("Login and ingress", "cloud-wasm-ec2-key key pair; SSH security-group "
         "rule restricted to My IP; HTTP/HTTPS ingress not enabled."),
        ("Instance setup", "Runtime packages were installed manually; no user-data or "
         "bootstrap script exists yet. Record the setup steps for reproducibility."),
        ("Root volume", "12 GiB gp3 EBS, encrypted with AWS-managed aws/ebs key; "
         "delete on termination enabled."),
        ("Runtime", "Host Python 3.14.4; Docker installed and verified; "
         "wasi-python 0.1.8 with Wasmtime 51.0.0 installed in a virtual environment."),
        ("Cost awareness", "Console showed c7i-flex.large Linux pricing of "
         "$0.0908/hour at selection time. EBS storage can continue to incur cost "
         "while stopped. Actual account charges were not checked for this report."),
    ], [1.55, 5.85])

    document.add_paragraph(
        "The small-file smoke test produced the same result hash in native Python, "
        "Docker, and WASI. The complete EC2 file-processing experiment completed "
        "five repetitions for each of three datasets and three environments (45 runs); "
        "the runner verified matching result hashes."
    )
    document.add_heading("EC2 file-processing averages", level=2)
    add_table(document, [
        "Dataset",
        "Native function (ms)",
        "Docker function (ms)",
        "WASI function (ms)",
        "Native E2E (ms)",
        "Docker E2E (ms)",
        "WASI E2E (ms)",
    ], [
        ("Small, 100 KiB", "0.852", "0.828", "2.677", "20.599", "330.962", "479.436"),
        ("Medium, 1 MiB", "8.429", "9.960", "22.536", "28.571", "346.266", "498.780"),
        ("Large, 5 MiB", "46.744", "51.820", "110.874", "68.312", "387.294", "593.183"),
    ], [1.2, 1.15, 1.1, 1.0, 1.0, 1.0, 1.0])
    document.add_paragraph(
        "The cloud runner wrote its CSV on EC2; it was copied to "
        "results/file_processing_ec2_results.csv. The local analyzer accepts an "
        "optional CSV path and wrote EC2-specific charts without replacing local charts."
    )

    document.add_heading("S3-backed EC2 experiment", level=2)
    document.add_paragraph(
        "A private general-purpose S3 bucket was configured in eu-north-1 with "
        "Block Public Access enabled, versioning enabled, and default SSE-S3 "
        "encryption. The bucket has raw/, processed/, and results/ prefixes. "
        "The EC2 instance uses the CloudWasmEc2S3Role instance profile; the runner "
        "uses temporary role credentials from the instance metadata service, not "
        "static AWS keys. The role reads raw/ inputs and writes result objects under results/."
    )
    document.add_paragraph(
        "Seven project input/metadata objects were uploaded to raw/. The updated "
        "file-processing runner downloads each text dataset to temporary EC2 storage "
        "before timing benchmark executions, then uploads two CSVs to S3. Download "
        "time is measured separately and is excluded from function and end-to-end "
        "runtime measurements. The complete run passed 45 trials and verified "
        "matching result hashes across native Python, Docker, and WebAssembly."
    )
    add_table(document, [
        "Dataset",
        "Native function (ms)",
        "Docker function (ms)",
        "WASI function (ms)",
        "Native E2E (ms)",
        "Docker E2E (ms)",
        "WASI E2E (ms)",
    ], [
        ("Small, 100 KiB", "0.887", "1.019", "4.298", "21.939", "454.631", "711.775"),
        ("Medium, 1 MiB", "9.240", "10.323", "27.137", "30.012", "348.841", "513.436"),
        ("Large, 5 MiB", "47.863", "51.349", "112.554", "69.726", "388.117", "601.383"),
    ], [1.2, 1.15, 1.1, 1.0, 1.0, 1.0, 1.0])
    document.add_paragraph(
        "The single observed S3 input-download times were 158.444 ms (100 KiB), "
        "151.428 ms (1 MiB), and 73.449 ms (5 MiB). Each file was downloaded once, "
        "so these are individual observations, not repeated-run averages; the "
        "variation should not be interpreted as a reliable throughput trend."
    )
    document.add_paragraph(
        "The raw benchmark CSV and S3 transfer CSV were uploaded as "
        "results/file_processing_s3_results.csv and "
        "results/file_processing_s3_transfer_results.csv, then downloaded locally. "
        "The local analyzer generated separate S3-backed charts."
    )

    document.add_heading("AWS architecture diagram (deployed resources)", level=1)
    document.add_paragraph(
        "This diagram reflects the deployed VPC, benchmark EC2, S3 bucket and "
        "Gateway Endpoint, plus the B6 ALB and two-AZ private Auto Scaling group. "
        "Subnet CIDRs and endpoint route-table associations were verified from AWS "
        "console screenshots. Benchmark EC2 S3 traffic uses the public route through "
        "the Internet Gateway; the endpoint is not associated with the benchmark "
        "subnet's route table. The B6 demo service does not use S3."
    )
    add_chart(document, "Current AWS footprint; B6 scale-out is configured but untested.", "aws_architecture.png")
    document.add_heading("Charts", level=1)
    for caption, filename in CHARTS:
        add_chart(document, caption, filename)

    document.add_heading("Project artifact map", level=1)
    add_table(document, ["Path", "Contents"], [
        ("benchmarks/", "Hello World, Mandelbrot, matrix multiplication, and file-processing programs."),
        ("README.md", "Project overview, setup/reproduction commands, AWS configuration, security, and known limitations."),
        ("scripts/", "Data/diagram generators, experiment runners, the B6 user-data bootstrap, analysis/plotting, and Word-report generators."),
        ("data/input/", "Seeded matrix JSON; 100 KiB, 1 MiB, and 5 MiB text inputs; file metadata."),
        ("docker/Dockerfile", "Python 3.13 slim image copies benchmark programs and data/input."),
        ("results/", "Local, EC2, and S3-backed benchmark CSVs plus S3 input-transfer timings."),
        ("reports/", "Benchmark charts, AWS architecture diagram, dated progress report, and final report draft."),
    ], [1.55, 5.85])

    document.add_heading("Reproduction commands", level=1)
    document.add_paragraph(
        "Run these from the project root in PowerShell. Activate the virtual "
        "environment first; Docker and WASI tools must be available."
    )
    for command in (
        r".\venv\Scripts\Activate.ps1",
        "python scripts\\generate_matrix_data.py",
        "python scripts\\generate_file_data.py",
        "docker build -t hello-world-docker -f docker\\Dockerfile .",
        "python scripts\\benchmark_runner.py",
        "python scripts\\run_matrix_experiment.py",
        "python scripts\\run_file_experiment.py",
        "python scripts\\analyze_matrix_results.py",
        "python scripts\\analyze_file_results.py",
        "python scripts\\analyze_file_results.py results\\file_processing_ec2_results.csv",
        "python scripts\\run_file_experiment.py --s3-bucket <bucket-name>  # run on EC2 with its instance role",
        "python scripts\\analyze_file_results.py results\\file_processing_s3_results.csv",
        "python scripts\\generate_aws_architecture.py",
        "python scripts\\generate_progress_report.py",
        "python scripts\\generate_final_report.py",
    ):
        paragraph = document.add_paragraph()
        paragraph.paragraph_format.left_indent = Inches(0.2)
        paragraph.paragraph_format.space_after = Pt(2)
        run = paragraph.add_run(command)
        run.font.name = "Consolas"
        run.font.size = Pt(8.5)

    document.add_heading("Rubric progress and remaining work", level=1)
    add_table(document, ["Rubric", "Status", "Evidence / remaining"], [
        ("A1 Problem and proposal", "Draft complete", "The final-report draft defines the problem, objectives, proposed WASI alternative to Docker, hypothesis, limitations, and recent related work; adapt to any instructor feedback."),
        ("A2 Working prototype", "Substantially done", "Four local workloads run; file-processing workload also ran end-to-end on EC2."),
        ("A3 Results vs baseline", "Draft complete", "The final-report draft contains Docker/native/WASI comparison tables, charts, measured results, and limitations; review interpretation, figures, and citations for the standard academic format."),
        ("A4 Reproducibility", "Verified", "On 2026-12-19, cloned public main at 59d2975 into a clean directory, created a Python 3.13 environment, installed requirements and wasi-python, generated inputs, built the Docker image, and passed the Mandelbrot, matrix, and file-processing runners across Native, Docker, and WebAssembly."),
        ("B1 Architecture", "Updated draft", "Diagram includes the benchmark EC2/S3 path and the deployed B6 ALB, target group, two-AZ private Auto Scaling group, and B7 CloudWatch status; retain console screenshots as evidence."),
        ("B2 EC2 compute gate", "Workload verified", "Real workload ran on EC2; AMI, instance type, AZ, subnet, key pair, and EBS are recorded. Retain console/log evidence, document manual setup, and stop when idle."),
        ("B3 S3 and EBS", "Implemented; evidence verified", "Console evidence confirms S3 versioning enabled, Block Public Access on, default SSE-S3 encryption, and the benchmark EC2 root volume is 12 GiB gp3, in-use, and encrypted. The EC2 role reads raw/ inputs and writes benchmark/transfer CSVs under results/."),
        ("B4 IAM and security", "Implemented; retain evidence", "SSH is restricted to My IP; CloudWasmEc2S3Role uses temporary instance-profile credentials. Four IAM users (ahmed-tamer, alhussein-ahmed, yahia-ahmed, youssef-nasser) were created and verified, each with CloudWasmProjectMemberReadOnly attached directly. No passwords or access keys were created; retain IAM console evidence."),
        ("B5 VPC networking", "Implemented; evidence verified", "Two-AZ subnet CIDRs, public and private route entries, S3 endpoint prefix-list routes, and EC2 security-group ingress/egress were checked against AWS console screenshots. Keep redacted screenshots for submission; the exact public source IP is not included in the report."),
        ("B6 Scaling/availability", "Deployed; scale-out untested", "Launch template and internet-facing ALB are deployed; cloud-wasm-b6-asg has two healthy t3.micro instances in private subnets across eu-north-1a and eu-north-1b. HTTP:80 forwards to HTTP:8080 with /health checks. CPU target tracking is enabled at 50% with 300-second warmup; desired/min/max are 2/2/3. Automatic scale-out was not verified; a temporary 1% target did not add an instance under idle load and was restored to 50%. The resources are being retained for the live demo and may incur charges."),
        ("B7 CloudWatch", "Implemented; deployment verified", "CloudWatch Agent is running on EC2; application log stream and CPU/memory dashboard were verified. CloudWasm-EC2-HighCPU is configured for CPUUtilization >= 80% for 1 of 1 five-minute datapoints, matching EC2 basic monitoring; no notification action is configured. The alarm was verified in the OK state. The verification benchmark logged Native Python and Docker results, then failed at WebAssembly because wasi-python is not installed on EC2."),
        ("C1-C3 Bonus", "Skipped", "Bonus objectives are intentionally excluded from project scope."),
        ("D1-D2 Delivery", "D1 draft; D2 pending", "A standard-format final-report draft exists because no instructor template was provided. Proofread and finalize D1; prepare presentation and live AWS demonstration last."),
    ], [1.45, 1.2, 4.75])

    document.add_heading("Cautions and next steps", level=1)
    add_bullets(document, [
        "The $100 Free Plan credit is not a hard spending cap. Avoid leaving compute, "
        "load balancers, NAT gateways, or other paid resources active unnecessarily.",
        "The S3-backed workflow stages each input from S3 to temporary EC2 storage "
        "before running the benchmark; S3 transfer times are recorded separately. "
        "The single download observation per size is insufficient for a throughput claim.",
        "Local and cloud runs used different hardware and Python versions. The local "
        "WASI interpreter appeared to use CPython 3.15; EC2 host Python is 3.14.4 and "
        "the Docker image uses Python 3.13. Treat local, EC2, and S3-backed runs as "
        "separate configurations, not a controlled same-machine comparison.",
        "The clean-clone reproducibility check and B3 storage evidence are complete; "
        "the README, architecture diagram, and report drafts now reflect the B6 "
        "deployment. Next, review the final report against instructor guidance and "
        "prepare the presentation; keep B6 resources only through the live demo, "
        "then delete the ALB and Auto Scaling group to limit ongoing charges.",
    ])

    document.add_paragraph(
        f"Generated on {STATUS_DATE.isoformat()} from project artifacts and the "
        "work completed in the project sessions. This is a progress record, not the "
        "final submitted technical report."
    )
    document.save(OUTPUT_FILE)
    print(f"Saved {OUTPUT_FILE}")


if __name__ == "__main__":
    build_document()
