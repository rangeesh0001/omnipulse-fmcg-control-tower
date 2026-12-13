pipeline {
    agent any

    options {
        timestamps()
        timeout(time: 25, unit: 'MINUTES')
        disableConcurrentBuilds()
    }

    environment {
        AWS_REGION          = 'ap-south-1'
        AWS_ACCOUNT_ID      = credentials('aws-account-id')
        ECR_BACKEND_REPO    = "${AWS_ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com/omnipulse-backend"
        ECR_FRONTEND_REPO   = "${AWS_ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com/omnipulse-frontend"
        ECS_CLUSTER         = 'omnipulse-prod-cluster'
        ECS_BACKEND_SERVICE = 'omnipulse-backend-svc'
        ECS_FRONTEND_SVC    = 'omnipulse-frontend-svc'
        IMAGE_TAG           = "${env.BUILD_NUMBER}-${env.GIT_COMMIT.take(7)}"
    }

    stages {
        stage('1. Checkout & Git Audit') {
            steps {
                checkout scm
                sh 'git log -1 --stat'
            }
        }

        stage('2. Backend Unit, MIP & ML Gate (Pytest)') {
            steps {
                sh '''
                    python3 -m venv .venv
                    . .venv/bin/activate
                    pip install --no-cache-dir -r backend/requirements.txt
                    pytest -v tests/test_omnipulse.py
                '''
            }
        }

        stage('3. 200-Query GenAI Prompt A/B Guardrail Gate') {
            steps {
                sh '''
                    . .venv/bin/activate
                    python3 -c "
from backend.seed_data import seed_database
from backend.copilot import copilot_engine
seed_database(force=False)
res = copilot_engine.run_200_query_ab_eval()
print('A/B Eval:', res['ci_deploy_gate'], 'VarB Hallucination:', res['variant_b']['hallucination_rate_pct'])
assert res['variant_b']['hallucination_rate_pct'] == 0.0, 'DEPLOY BLOCKED: Variant B hallucinated!'
assert res['ci_deploy_gate'] == 'PASS'
"
                '''
            }
        }

        stage('4. Frontend Typecheck & Production Build') {
            steps {
                dir('frontend') {
                    sh '''
                        npm ci
                        npm run build
                    '''
                }
            }
        }

        stage('5. Multi-Stage Docker Build') {
            steps {
                sh '''
                    docker build -f backend/Dockerfile -t ${ECR_BACKEND_REPO}:${IMAGE_TAG} -t ${ECR_BACKEND_REPO}:latest .
                    docker build -f frontend/Dockerfile -t ${ECR_FRONTEND_REPO}:${IMAGE_TAG} -t ${ECR_FRONTEND_REPO}:latest .
                '''
            }
        }

        stage('6. Push Images to Amazon ECR') {
            when { branch 'main' }
            steps {
                withCredentials([[$class: 'AmazonWebServicesCredentialsBinding', credentialsId: 'aws-ecr-ecs-deployer']]) {
                    sh '''
                        aws ecr get-login-password --region ${AWS_REGION} | docker login --username AWS --password-stdin ${AWS_ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com
                        docker push ${ECR_BACKEND_REPO}:${IMAGE_TAG}
                        docker push ${ECR_BACKEND_REPO}:latest
                        docker push ${ECR_FRONTEND_REPO}:${IMAGE_TAG}
                        docker push ${ECR_FRONTEND_REPO}:latest
                    '''
                }
            }
        }

        stage('7. Deploy to Amazon ECS Fargate & Verify Health') {
            when { branch 'main' }
            steps {
                withCredentials([[$class: 'AmazonWebServicesCredentialsBinding', credentialsId: 'aws-ecr-ecs-deployer']]) {
                    sh '''
                        aws ecs update-service --cluster ${ECS_CLUSTER} --service ${ECS_BACKEND_SERVICE} --force-new-deployment --region ${AWS_REGION}
                        aws ecs update-service --cluster ${ECS_CLUSTER} --service ${ECS_FRONTEND_SVC} --force-new-deployment --region ${AWS_REGION}
                        aws ecs wait services-stable --cluster ${ECS_CLUSTER} --services ${ECS_BACKEND_SERVICE} ${ECS_FRONTEND_SVC} --region ${AWS_REGION}
                    '''
                }
            }
        }
    }

    post {
        success {
            echo "OmniPulse Control Tower ${IMAGE_TAG} passed ML + 200-Query GenAI Guardrail Gates and deployed cleanly."
        }
        failure {
            echo "Pipeline failed — ECS deployment blocked; inspect Pytest / Prompt A/B Gate logs."
        }
    }
}
