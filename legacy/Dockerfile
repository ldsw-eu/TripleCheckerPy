# PHP Dockerfile for original TripleChecker
FROM php:8.3-apache

# Install git to clone ARC2
RUN apt-get update && \
    apt-get install -y --no-install-recommends git && \
    rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /var/www/html

# Copy application files
COPY . /var/www/html/

# Create cache directory with proper permissions
RUN mkdir -p /var/www/html/cache && \
    chown -R www-data:www-data /var/www/html/cache && \
    chmod 777 /var/www/html/cache

# Clone ARC2 library into lib directory
RUN cd /var/www/html/lib && \
    git clone https://github.com/semsol/arc2.git arc2 && \
    chown -R www-data:www-data arc2

# Enable Apache rewrite module (if needed)
RUN a2enmod rewrite

# Suppress PHP 8.3 deprecation warnings (ARC2 is old library)
RUN echo "error_reporting = E_ALL & ~E_DEPRECATED & ~E_STRICT" >> /usr/local/etc/php/conf.d/error-reporting.ini

# Expose port 80
EXPOSE 80

# Apache will run as www-data by default
CMD ["apache2-foreground"]
