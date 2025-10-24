# SoftHub - Software Marketplace with Paynow Integration

A comprehensive web application for a multi-vendor software marketplace with integrated Paynow payment processing. All users must register and log in before they can purchase or download software.

## Features

### User Features
- Must register and log in before accessing any downloads
- Browse software by category or developer
- Purchase software securely via Paynow mobile money
- Receive unique download links after payment
- Real-time payment status tracking

### Developer Features
- Sign up / Login with developer role
- Upload software files and set prices
- Track downloads and revenue
- Professional developer dashboard with terminal-style UI
- Receive payouts after software sales

### Admin Features
- Approve developer accounts
- View all software, users, and payments
- Manage payouts and transactions
- Full administrative control panel

### Payment Integration
- **Paynow Integration**: Full mobile money payment processing
- **Multiple Payment Methods**: Ecocash, OneMoney, Telecash support
- **Real-time Status Checking**: Live payment status updates
- **Transaction Tracking**: Complete payment history and logging
- **Secure Payment Flow**: End-to-end encrypted transactions

## Installation & Setup

### Prerequisites
- Python 3.11+
- pip package manager
- Paynow merchant account (for payment processing)

### Development Setup

1. **Clone the Repository**
   ```bash
   git clone <repository-url>
   cd softhub
   ```

2. **Create Virtual Environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure Environment**
   ```bash
   cp .env.example .env
   # Edit .env with your actual credentials
   ```

5. **Initialize Database**
   ```bash
   python app.py
   ```

6. **Run Development Server**
   ```bash
   export FLASK_ENV=development
   python app.py
   ```
   The application will be available at `http://localhost:5000`

### Production Deployment

#### Option 1: Direct Server Deployment

1. **Configure Production Environment**
   ```bash
   cp .env.example .env
   # Edit .env with production values
   export FLASK_ENV=production
   export FLASK_SECRET_KEY=your-super-secret-key
   ```

2. **Run Production Server**
   ```bash
   ./start.sh
   ```
   The application will be available at `http://localhost:8000`

#### Option 2: Docker Deployment

1. **Build and Run with Docker Compose**
   ```bash
   docker-compose up -d
   ```
   The application will be available at `http://localhost`

#### Option 3: Manual Gunicorn Deployment

1. **Install Gunicorn**
   ```bash
   pip install gunicorn
   ```

2. **Run with Gunicorn**
   ```bash
   gunicorn --config gunicorn.conf.py app:app
   ```

### Environment Configuration

Copy `.env.example` to `.env` and configure:

```env
FLASK_ENV=production
FLASK_SECRET_KEY=your-super-secret-key-change-this-in-production
PAYNOW_INTEGRATION_ID=your_paynow_integration_id
PAYNOW_INTEGRATION_KEY=your_paynow_integration_key
```

### Health Check

The application includes a health check endpoint at `/health` for monitoring.

## Payment Flow

1. **User Registration/Login**: Users must create an account and log in
2. **Browse Software**: Navigate to `/browse` to see available software
3. **Select Software**: Click on software to view details
4. **Initiate Payment**: Choose payment method (Ecocash, OneMoney, Telecash)
5. **Mobile Payment**: Receive payment prompt on mobile phone
6. **Complete Payment**: Enter mobile money PIN to authorize
7. **Status Tracking**: Real-time payment status updates
8. **Access Software**: Upon successful payment, access download links

## API Endpoints

### Payment Endpoints
- `POST /process_payment/<software_id>` - Initiate payment
- `GET /payment_status` - Check payment status
- `POST /check_payment_status` - AJAX status checking
- `POST /paynow_result` - Paynow result callback
- `GET /paynow_return` - Paynow return URL

### Software Endpoints
- `GET /browse` - Browse available software
- `GET /software/<id>` - Software detail page
- `GET /download/<id>` - Download software (authenticated users only)

### User Management
- `GET/POST /login` - User login
- `GET/POST /signup` - User registration
- `GET /logout` - User logout
- `GET /developer` - Developer dashboard
- `GET /admin` - Admin panel

## Database Schema

### Main Database (SQLite)
- **users**: User accounts and roles
- **software**: Software listings and metadata
- **categories**: Software categories

### Paynow Database (SQLite)
- **paynow_transactions**: Payment transaction records
- Tracks payment status, references, and metadata

## Configuration

### Environment Variables
- `PAYNOW_INTEGRATION_ID`: Your Paynow integration ID
- `PAYNOW_INTEGRATION_KEY`: Your Paynow integration key
- `FLASK_SECRET_KEY`: Flask application secret key
- `FLASK_ENV`: Development/Production environment

### Supported Payment Methods
- **Ecocash**: Zimbabwe's largest mobile money network
- **OneMoney**: NetOne's mobile money service
- **Telecash**: Telecel's mobile money platform
- **Paynow**: Direct bank account payments

## Security Features

- **Session-based Authentication**: Secure user sessions with HTTPOnly and Secure flags
- **Role-based Access Control**: Different permissions for users, developers, admins
- **CSRF Protection**: Form security with Flask-WTF
- **Input Validation**: Comprehensive form validation
- **Secure File Uploads**: File type and size restrictions
- **Payment Verification**: Real-time payment status checking
- **Security Headers**: X-Frame-Options, X-Content-Type-Options, CSP headers
- **Environment Variable Secrets**: No hardcoded secrets in production
- **Production Logging**: Structured logging with log rotation

## Production Features

- **WSGI Server**: Gunicorn for production serving
- **Reverse Proxy**: Nginx for static file serving and load balancing
- **Docker Support**: Containerized deployment with Docker Compose
- **Health Checks**: Application health monitoring endpoint
- **Log Rotation**: Automatic log file rotation and management
- **Graceful Shutdown**: Proper application shutdown handling
- **Static File Optimization**: Long-term caching headers for static assets
- **Gzip Compression**: Response compression for better performance

## Development

### Project Structure
```
softhub/
├── app.py                 # Main Flask application
├── requirements.txt       # Python dependencies
├── .env.example          # Environment configuration template
├── static/               # CSS, JS, images
│   ├── style.css
│   ├── script.js
│   └── payment_status.js
├── templates/            # HTML templates
│   ├── base.html
│   ├── index.html
│   ├── browse.html
│   ├── software_detail.html
│   ├── payment.html
│   ├── payment_status.html
│   └── ...
└── instance/            # Database files
    └── softmarket.db
```

### Adding New Features
1. Create templates in `templates/` directory
2. Add static assets to `static/` directory
3. Update routes in `app.py`
4. Test thoroughly with different payment methods

## Troubleshooting

### Common Issues
1. **Paynow credentials not working**: Verify integration ID and key
2. **Payment status not updating**: Check poll URL configuration
3. **Mobile payment not received**: Verify mobile number format
4. **Database errors**: Run `python app.py` to reinitialize

### Debug Mode
Enable debug mode by setting `FLASK_ENV=development` in your `.env` file.

## Support

For technical support or questions about the Paynow integration:
1. Check Paynow merchant dashboard
2. Review transaction logs in the database
3. Check browser console for JavaScript errors
4. Verify environment variables are set correctly

## License

This project is licensed under the MIT License - see the LICENSE file for details.
