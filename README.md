# AgriSupplyChain - Blockchain Agricultural Supply Chain Platform

A comprehensive blockchain-based platform ensuring transparency in agricultural supply chains, fair trade for farmers, and trust for consumers through AI-powered matching and immutable ledger technology.

## 🌱 Features

### Core Functionality
- **Blockchain Integration**: All transactions recorded on Ethereum blockchain for complete transparency
- **AI-Powered Matching**: Smart algorithm connects farmers with consumers based on multiple criteria
- **Dual User System**: Separate dashboards for farmers and consumers
- **Location Services**: Geographic-based matching for reduced transportation costs
- **Quality Assurance**: Grade certification and quality verification system

### Farmer Features
- Crop listing with photos, quantity, pricing, and quality grades
- Farm location and harvest date management
- Blockchain transaction recording
- Sales dashboard and analytics
- Direct consumer connections

### Consumer Features
- Request submission with specific requirements
- AI-generated matches with scoring
- Quality and location preferences
- Transaction history and tracking
- Verified farmer profiles

### AI Matching Algorithm
- Price compatibility analysis (30% weight)
- Quantity availability matching (25% weight)
- Location proximity calculation (20% weight)
- Crop type similarity (15% weight)
- Quality requirements assessment (10% weight)
- Freshness scoring (bonus points)

## 🚀 Quick Start

### Prerequisites
1. **Python 3.8+** installed
2. **Ganache** running on `http://127.0.0.1:7545`
3. **Git** for cloning (optional)

### Installation

1. **Clone or Download** the project files to your local directory

2. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Start Ganache**:
   - Launch Ganache application
   - Ensure it's running on `http://127.0.0.1:7545`
   - Click "QUICKSTART" for default settings

4. **Run the Application**:
   ```bash
   python app.py
   ```

5. **Access the Platform**:
   - Open your browser and navigate to `http://localhost:5000`
   - Register as a farmer or consumer
   - Start using the platform!

## 📁 Project Structure

```
AgriSupplyChain/
├── app.py                      # Main Flask application
├── requirements.txt            # Python dependencies
├── README.md                  # Project documentation
├── agri_supply_chain.db       # SQLite database (created automatically)
├── templates/                 # HTML templates
│   ├── base.html             # Base template with navigation
│   ├── home.html             # Home page
│   ├── login.html            # Login page
│   ├── register.html         # Registration page
│   ├── farmer_dashboard.html # Farmer dashboard
│   ├── consumer_dashboard.html # Consumer dashboard
│   ├── add_crop.html         # Add crop form
│   ├── add_consumer_request.html # Consumer request form
│   └── view_matches.html     # View AI matches
├── static/                    # Static assets
│   ├── css/
│   │   └── style.css         # Custom CSS styling
│   ├── js/
│   │   └── script.js         # JavaScript functionality
│   └── uploads/              # User uploaded images
```

## 🔧 Configuration

### Environment Variables
Create a `.env` file for production:
```env
SECRET_KEY=your_secret_key_here
DATABASE_URL=sqlite:///agri_supply_chain.db
GANACHE_URL=http://127.0.0.1:7545
```

### Blockchain Settings
- **Network**: Ganache (development)
- **Chain ID**: 1337
- **RPC URL**: `http://127.0.0.1:7545`
- **Gas Limit**: 30,000,000
- **Gas Price**: Auto-detected

## 📊 Database Models

### User Model
- Authentication (login ID, password, email)
- Profile information (name, phone, location)
- User type (farmer/consumer)
- Blockchain wallet address
- Farmer-specific fields (farm name, size, experience)

### Crop Model
- Crop details (name, quantity, price, quality grade)
- Farm location and harvest date
- Photo uploads
- Blockchain transaction hash
- Availability status

### Consumer Request Model
- Request specifications (crop, quantity, max price)
- Location and delivery preferences
- Quality requirements
- Active status tracking

### Match Model
- AI-generated matches between farmers and consumers
- Match scoring and recommendations
- Transaction status tracking
- Blockchain verification

## 🤖 AI Matching System

### Algorithm Components
1. **TF-IDF Vectorization**: Text similarity analysis
2. **Geographic Distance**: Location proximity calculation
3. **Price Analysis**: Budget compatibility checking
4. **Quality Matching**: Grade requirement assessment
5. **Freshness Scoring**: Harvest date consideration

### Match Scoring
- **0.8 - 1.0**: Excellent match (highly recommended)
- **0.6 - 0.8**: Good match (recommended)
- **0.4 - 0.6**: Fair match (consider)
- **0.0 - 0.4**: Poor match (avoid)

## 🔒 Security Features

### Authentication
- Secure password hashing with Werkzeug
- Session management with Flask-Login
- CSRF protection with Flask-WTF

### Blockchain Security
- Immutable transaction records
- Cryptographic wallet addresses
- Smart contract validation

### Data Protection
- Input validation and sanitization
- SQL injection prevention
- File upload security
- XSS protection

## 🌐 API Endpoints

### User Management
- `POST /register` - User registration
- `POST /login` - User authentication
- `GET /logout` - User logout

### Farmer Operations
- `GET /farmer_dashboard` - Farmer dashboard
- `POST /add_crop` - Add new crop listing

### Consumer Operations
- `GET /consumer_dashboard` - Consumer dashboard
- `POST /add_consumer_request` - Submit request
- `GET /view_matches` - View AI matches
- `POST /accept_match/<id>` - Accept match

### API Data
- `GET /api/matches/<request_id>` - Get match data (JSON)

## 📱 User Interface

### Design Principles
- **Responsive Design**: Works on desktop, tablet, and mobile
- **Modern UI**: Bootstrap 5 with custom styling
- **Accessibility**: WCAG compliant design
- **User Experience**: Intuitive navigation and workflows

### Key Pages
1. **Home Page**: Platform overview and features
2. **Registration**: Multi-step form with validation
3. **Dashboard**: Role-specific interfaces
4. **Forms**: Dynamic forms with real-time validation
5. **Matches**: AI-generated match recommendations

## 🧪 Testing

### Manual Testing Checklist
- [ ] User registration and login
- [ ] Farmer crop listing
- [ ] Consumer request submission
- [ ] AI matching functionality
- [ ] Match acceptance process
- [ ] Blockchain transaction recording
- [ ] Image upload functionality
- [ ] Responsive design testing

### Automated Testing
```bash
# Run tests (when implemented)
python -m pytest tests/
```

## 🚀 Deployment

### Production Setup
1. **Environment Setup**:
   ```bash
   export FLASK_ENV=production
   export SECRET_KEY=your_production_secret
   ```

2. **Database Setup**:
   ```bash
   python -c "from app import app, db; app.app_context().push(); db.create_all()"
   ```

3. **Web Server**:
   ```bash
   # Using Gunicorn
   pip install gunicorn
   gunicorn -w 4 -b 0.0.0.0:8000 app:app
   ```

### Docker Deployment
```dockerfile
# Dockerfile example
FROM python:3.9-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
EXPOSE 5000
CMD ["python", "app.py"]
```

## 🤝 Contributing

### Development Guidelines
1. Follow PEP 8 style guidelines
2. Write meaningful commit messages
3. Test all new features
4. Update documentation

### Feature Requests
- Mobile app development
- Advanced analytics dashboard
- Multi-currency support
- Smart contract integration
- Real-time notifications

## 📞 Support

### Common Issues

1. **Ganache Connection Error**:
   - Ensure Ganache is running on port 7545
   - Check if firewall is blocking the connection

2. **Database Error**:
   - Delete `agri_supply_chain.db` and restart
   - Check file permissions

3. **Image Upload Error**:
   - Ensure `static/uploads` directory exists
   - Check file size limits (16MB max)

### Contact Information
- **Email**: info@agrisupplychain.com
- **Documentation**: See inline code comments
- **Issues**: Report via GitHub issues (if available)

## 📄 License

This project is for educational and demonstration purposes. Please ensure compliance with local regulations when deploying in production.

## 🙏 Acknowledgments

- **Web3.py**: Ethereum blockchain integration
- **Flask**: Web framework
- **Bootstrap**: UI framework
- **scikit-learn**: Machine learning algorithms
- **Geopy**: Location services

---

**Built with ❤️ for sustainable agriculture and fair trade**
