pipeline {
    agent any
    options { skipDefaultCheckout(true) }
    triggers { pollSCM('H/2 * * * *') }
    stages {
        stage('Checkout') { steps { checkout scm } }
        stage('Install') { steps { script {
            if (isUnix()) { sh 'python3 -m venv .venv'; sh '.venv/bin/pip install -r requirements.txt' }
            else { bat 'python -m venv .venv'; bat '.venv\\Scripts\\pip install -r requirements.txt' } } } }
        stage('Test') { steps { script {
            if (isUnix()) { sh '.venv/bin/python -m unittest discover -s tests -t . -v' }
            else { bat '.venv\\Scripts\\python -m unittest discover -s tests -t . -v' } } } }
    }
**}**