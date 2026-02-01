[readme.txt](https://github.com/user-attachments/files/24991558/readme.txt)
 PsyAI - Mental Health Platform

A full-stack mental health platform featuring 3 user dashboards (Client, Therapist, Admin) with real-time session booking, payment processing, and secure authentication.

🎥 Demo
![Demo](demo.mp4)

✨ Features
- Role-Based Dashboards: Client, Therapist, and Admin interfaces
- Real-Time Booking: Google Calendar/Meet integration
- Payment Processing: Stripe & PayPal integration
- Secure Authentication: JWT tokens, 2FA, IP blocking
- Real-Time Notifications: WhatsApp, SMS, in-app alerts

 🛠️ Technologies
- Frontend: React, JavaScript/JSX, HTML, CSS
- Backend: Django REST Framework, PostgreSQL
- APIs: Stripe, PayPal, Google Calendar, WhatsApp Business API
- Security: JWT, 2FA, Login attempt tracking

▶️ Setup Instructions
bash
Frontend
cd frontend
npm install
npm start

Backend
cd backend
python manage.py runserver
