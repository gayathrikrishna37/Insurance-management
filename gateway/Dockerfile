# Docker image for the API GATEWAY (nginx). It contains no business logic: it only forwards
# /api/users/... to user-service, /api/claims/... to claim-service, and so on (see nginx.conf).
#   docker build -t <dockerhub-user>/insurance-gateway:1.0 gateway
FROM nginx:1.27-alpine

# Replace nginx's default website with our routing rules
COPY nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 80
