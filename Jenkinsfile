// Declarative Jenkins pipeline - the same stages as .github/workflows/ci-cd.yml,
// provided so the project can be built on a self-hosted Jenkins controller.
pipeline {
    agent any

    environment {
        IMAGE = "meddata:${env.BUILD_NUMBER}"
        VENV  = ".venv"
    }

    options {
        timestamps()
        buildDiscarder(logRotator(numToKeepStr: '20'))
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        stage('Install dependencies') {
            steps {
                sh '''
                    python3 -m venv ${VENV}
                    . ${VENV}/bin/activate
                    pip install --upgrade pip
                    pip install -r requirements-dev.txt
                '''
            }
        }

        stage('Lint') {
            steps {
                sh '. ${VENV}/bin/activate && ruff check .'
            }
        }

        stage('Unit tests') {
            steps {
                sh '. ${VENV}/bin/activate && pytest -m "not integration"'
            }
        }

        stage('Integration tests (FTP)') {
            steps {
                sh '. ${VENV}/bin/activate && pytest -m integration'
            }
        }

        stage('Package (Docker build)') {
            steps {
                sh 'docker build -t ${IMAGE} .'
            }
        }

        stage('Smoke test image') {
            steps {
                sh 'docker run --rm ${IMAGE} cli.py self-test'
            }
        }

        stage('Deploy') {
            when {
                branch 'main'
            }
            steps {
                sh 'APP_IMAGE=${IMAGE} docker compose up --exit-code-from app --abort-on-container-exit'
            }
        }
    }

    post {
        always {
            junit allowEmptyResults: true, testResults: 'test-results.xml'
            archiveArtifacts artifacts: 'coverage.xml', allowEmptyArchive: true
        }
    }
}
