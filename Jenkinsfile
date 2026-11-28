pipeline {
    agent any

    options {
        timestamps()
    }

    environment {
        APP_HOST = '192.168.56.11'
        APP_USER = 'vagrant'
        APP_DIR = '/home/vagrant/SmartTaskProject'
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        stage('Deploy to Application VM') {
            steps {
                sshagent(credentials: ['application-ssh']) {
                    sh '''
                        set -e

                        ssh ${APP_USER}@${APP_HOST} "mkdir -p ${APP_DIR}"

                        scp -r docker-compose.yml database ai-service backend frontend \
                            ${APP_USER}@${APP_HOST}:${APP_DIR}/

                        ssh ${APP_USER}@${APP_HOST} "
                            cd ${APP_DIR} &&
                            docker compose up -d --build --remove-orphans &&
                            docker compose ps
                        "
                    '''
                }
            }
        }
    }
}