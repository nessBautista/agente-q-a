# Commands for working on agent-chat. Run `just` to list them.

export AWS_PROFILE := env_var_or_default("AWS_PROFILE", "voc-deploy")
export AWS_REGION := env_var_or_default("AWS_REGION", "us-east-2")

# List the recipes
default:
    @just --list

# --- On your Mac ---

# Start the development container
up:
    docker compose up --build

# Run the backend tests in the container
test:
    docker compose run --rm -e LANGSMITH_TRACING=false backend pytest -q

# Ask the local agent one question (needs `just up` running)
ask question:
    docker compose exec backend python scripts/ask.py ws://localhost:8000/ws "{{question}}"

# Open the chat's graph in LangGraph Studio (Chrome, signed in to LangSmith).
# If the port is taken: just lang-studio 2025
lang-studio port="2024":
    @echo "Open: https://smith.langchain.com/studio/?baseUrl=http://127.0.0.1:{{port}}"
    docker compose run --rm --build -p 127.0.0.1:{{port}}:2024 studio

# Install the web client's packages (run once, and after changing package.json)
web-install:
    docker compose run --rm web npm install

# Run the web client's tests
web-test:
    docker compose run --rm web npm test

# Build the web client into backend/web_dist, where the backend serves it
web-build:
    docker compose run --rm web npm run build

# Create the evaluation dataset in LangSmith (run once)
eval-upload:
    docker compose run --rm backend python -m evaluation.upload

# Run one experiment over the test questions
eval name:
    docker compose run --rm -e SEARCH_PROVIDER backend python -m evaluation.run "{{name}}"

# Measure the search tool alone: is the reference page in the top results?
eval-retrieval:
    docker compose run --rm backend python -m evaluation.retrieval

# Download the pages listed in backend/corpus/urls.txt (skips the ones already saved)
collect:
    docker compose run --rm backend python -m corpus.collect

# Build the search index from backend/corpus/pages (calls the embedding model)
index:
    docker compose run --rm backend python -m corpus.index

# Search the local index and print the top results
search query:
    docker compose run --rm backend python -m corpus.search "{{query}}"

# --- On AWS: read ---

# Print the host's public address
ip:
    @aws cloudformation describe-stacks --stack-name agent-chat-host --query 'Stacks[0].Outputs[?OutputKey==`PublicIp`].OutputValue' --output text

# Print the instance ID
instance:
    @aws cloudformation describe-stacks --stack-name agent-chat-host --query 'Stacks[0].Outputs[?OutputKey==`InstanceId`].OutputValue' --output text

# Print the web client's https address
web-url:
    @aws cloudformation describe-stacks --stack-name agent-chat-host --query 'Stacks[0].Outputs[?OutputKey==`WebUrl`].OutputValue' --output text

# Print the access code to send with the address (it is the shared client token)
access-code:
    @aws secretsmanager get-secret-value --secret-id agent-chat/client-token --query SecretString --output text

# Show the server's recent logs
logs:
    aws logs tail /agent-chat/backend --since 10m

# Check that the server is up and has its keys
health:
    curl -s "http://$(just ip)/health" && echo && curl -s "http://$(just ip)/ready" && echo

# Ask the deployed agent one question
ask-aws question:
    #!/usr/bin/env bash
    set -euo pipefail
    export CLIENT_TOKEN="$(aws secretsmanager get-secret-value --secret-id agent-chat/client-token --query SecretString --output text)"
    docker compose run --rm -e CLIENT_TOKEN backend python scripts/ask.py "ws://$(just ip)/ws" "{{question}}"

# --- On AWS: change ---

# Update the foundation stack from infra/foundation.yaml (repository, secrets, logs)
deploy-foundation:
    aws cloudformation deploy --stack-name agent-chat-foundation --template-file infra/foundation.yaml

# Copy LANGSMITH_API_KEY from your .env to its secret on AWS, without printing it
set-langsmith-key:
    #!/usr/bin/env bash
    set -euo pipefail
    key="$(grep '^LANGSMITH_API_KEY=' .env | cut -d= -f2- | tr -d '\r' | tr -d '"')"
    [ -n "$key" ] || { echo "No LANGSMITH_API_KEY in .env"; exit 1; }
    aws secretsmanager put-secret-value --secret-id agent-chat/langsmith-api-key --secret-string "$key" --query Name --output text

# Update the host stack from infra/host.yaml, keeping its current parameters
deploy-host:
    aws cloudformation deploy --stack-name agent-chat-host --template-file infra/host.yaml --capabilities CAPABILITY_IAM

# Start the instance and wait until it accepts commands
start:
    aws ec2 start-instances --instance-ids "$(just instance)"
    aws ec2 wait instance-running --instance-ids "$(just instance)"
    @echo "Running. Give it a minute before 'just release' or 'just health'."

# Stop the instance
stop:
    aws ec2 stop-instances --instance-ids "$(just instance)"
    aws ec2 wait instance-stopped --instance-ids "$(just instance)"

# Build the current commit, push it, and run it on the instance
release: web-build
    #!/usr/bin/env bash
    set -euo pipefail
    tag="$(git rev-parse --short HEAD)"
    repo="$(aws cloudformation describe-stacks --stack-name agent-chat-foundation --query 'Stacks[0].Outputs[?OutputKey==`RepositoryUri`].OutputValue' --output text)"
    aws ecr get-login-password | docker login --username AWS --password-stdin "${repo%%/*}"
    docker buildx build --platform linux/arm64 --tag "$repo:$tag" --push backend
    aws ssm send-command --instance-ids "$(just instance)" \
      --document-name AWS-RunShellScript \
      --parameters "commands=['/usr/local/bin/agent-chat-run $tag']" \
      --query 'Command.CommandId' --output text
    echo "Released $tag. Check with 'just logs' in about thirty seconds."
