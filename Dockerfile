# Use an official Python runtime as a parent image
FROM python:3.10-slim-buster

# Set the working directory in the container
WORKDIR /app

# Copy the requirements file into the container at /app
COPY requirements.txt .

# Install any needed packages specified in requirements.txt
# Use --no-cache-dir to reduce image size
RUN pip install --no-cache-dir -r requirements.txt

# Copy the current directory contents into the container at /app
# Assuming your main application file is named 'main.py'
COPY . .

# Make port 8501 available to the world outside this container
EXPOSE 8501

# Run the Streamlit application
# --server.port=8501: Specifies the port Streamlit should listen on
# --server.address=0.0.0.0: Makes the application accessible from outside the container
CMD ["streamlit", "run", "main.py", "--server.port=8501", "--server.address=0.0.0.0"]