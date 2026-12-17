
# Use a lightweight Python base image.
FROM python:3.13-slim

# Set the working directory inside the container.
WORKDIR /app

# Create a non-root user for security.
RUN useradd --create-home appuser

# Copy project files into the container.
COPY . .

# Install project dependencies.
RUN pip install --no-cache-dir .

# Give the application user ownership of the project.
RUN chown -R appuser:appuser /app

# Run the application as a non-root user.
USER appuser

# Expose the FastAPI port.
EXPOSE 8000

# Start the FastAPI application.
CMD ["uvicorn", "tracking_api.main:app", "--host", "0.0.0.0", "--port", "8000"]
