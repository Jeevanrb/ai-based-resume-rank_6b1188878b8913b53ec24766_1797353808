@echo off
echo === Step 1: Build & Deploy Serverless Backend via AWS SAM ===
cd /d C:\Users\jeeva\ai-resume-ranker\backend
call sam build
call sam deploy --stack-name ai-resume-ranker-stack --resolve-s3 --capabilities CAPABILITY_IAM --region us-east-1

echo === Step 2: Verify Stack Outputs ===
call aws cloudformation describe-stacks --stack-name ai-resume-ranker-stack --region us-east-1 --query "Stacks[0].Outputs" --output table

echo === Step 3: Build & Deploy React Frontend to S3 ===
cd /d C:\Users\jeeva\ai-resume-ranker\frontend
call npm run build
call aws s3 sync dist/ s3://ai-resume-ranker-web-390402461827 --delete --region us-east-1

echo === Deployment Complete ===
echo Live Frontend URL: http://ai-resume-ranker-web-390402461827.s3-website-us-east-1.amazonaws.com
