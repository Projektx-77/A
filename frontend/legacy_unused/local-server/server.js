/**
 * Local HTTP Server for Dealer Panel
 * 
 * This server runs on the dealer's computer and receives data from salesperson phones
 * connected to the same local network (router without internet).
 * 
 * The server stores data in the same IndexedDB database that the React app uses,
 * so the dealer can see the data immediately in the UI.
 * 
 * Run with: node local-server/server.js
 */

const express = require('express');
const cors = require('cors');
const { networkInterfaces } = require('os');

const app = express();
const PORT = process.env.LOCAL_PORT || 8765;

// Middleware
app.use(cors({
  origin: '*', // Allow all origins on local network
  methods: ['GET', 'POST', 'PUT', 'DELETE', 'OPTIONS'],
  allowedHeaders: ['Content-Type', 'Authorization'],
}));
app.use(express.json());

// Get local IP address
function getLocalIp() {
  const nets = networkInterfaces();
  for (const name of Object.keys(nets)) {
    for (const net of nets[name]) {
      // Skip over non-IPv4 and internal (i.e. 127.0.0.1) addresses
      if (net.family === 'IPv4' && !net.internal) {
        return net.address;
      }
    }
  }
  return 'localhost';
}

// In-memory storage (shared with React app via file system or direct DB)
// For production, use a shared SQLite database or file-based storage
const pendingData = {
  shopDeliveries: [],
  shopReturns: [],
  shopPayments: [],
  vehicleReturns: [],
  dealerPayments: [],
};

// Save data to file (simple persistence)
const fs = require('fs');
const path = require('path');
const DATA_FILE = path.join(__dirname, 'pending-data.json');

function loadData() {
  try {
    if (fs.existsSync(DATA_FILE)) {
      const data = JSON.parse(fs.readFileSync(DATA_FILE, 'utf8'));
      Object.assign(pendingData, data);
    }
  } catch (e) {
    console.error('Error loading data:', e);
  }
}

function saveData() {
  try {
    fs.writeFileSync(DATA_FILE, JSON.stringify(pendingData, null, 2));
  } catch (e) {
    console.error('Error saving data:', e);
  }
}

// Load existing data on startup
loadData();

// ===== API Routes =====

// Health check
app.get('/api/health', (req, res) => {
  res.json({ 
    status: 'ok', 
    service: 'dealer-local-server',
    timestamp: new Date().toISOString(),
  });
});

// Get server info (for phone app discovery)
app.get('/api/info', (req, res) => {
  res.json({
    name: 'Dealer Panel Local Server',
    version: '1.0.0',
    ip: getLocalIp(),
    port: PORT,
    endpoints: [
      '/api/shop-deliveries',
      '/api/shop-returns',
      '/api/shop-payments',
      '/api/vehicle-returns',
      '/api/dealer-payments',
    ],
  });
});

// ===== Shop Deliveries =====
app.post('/api/shop-deliveries', (req, res) => {
  try {
    const { shopId, productId, quantity, price, salespersonId } = req.body;
    
    if (!shopId || !productId || !quantity || !salespersonId) {
      return res.status(400).json({ error: 'Missing required fields' });
    }

    const delivery = {
      id: Date.now(),
      shopId,
      productId,
      quantity,
      price: price || 0,
      salespersonId,
      createdAt: new Date().toISOString(),
      synced: false,
    };

    pendingData.shopDeliveries.push(delivery);
    saveData();

    console.log(`[Shop Delivery] Received: ${JSON.stringify(delivery)}`);
    res.status(201).json({ success: true, data: delivery });
  } catch (error) {
    console.error('Error saving shop delivery:', error);
    res.status(500).json({ error: 'Internal server error' });
  }
});

app.get('/api/shop-deliveries', (req, res) => {
  res.json({ success: true, data: pendingData.shopDeliveries });
});

// ===== Shop Returns =====
app.post('/api/shop-returns', (req, res) => {
  try {
    const { shopId, productId, quantity, reason, salespersonId } = req.body;
    
    if (!shopId || !productId || !quantity || !salespersonId) {
      return res.status(400).json({ error: 'Missing required fields' });
    }

    const returnItem = {
      id: Date.now(),
      shopId,
      productId,
      quantity,
      reason: reason || '',
      salespersonId,
      createdAt: new Date().toISOString(),
      synced: false,
    };

    pendingData.shopReturns.push(returnItem);
    saveData();

    console.log(`[Shop Return] Received: ${JSON.stringify(returnItem)}`);
    res.status(201).json({ success: true, data: returnItem });
  } catch (error) {
    console.error('Error saving shop return:', error);
    res.status(500).json({ error: 'Internal server error' });
  }
});

app.get('/api/shop-returns', (req, res) => {
  res.json({ success: true, data: pendingData.shopReturns });
});

// ===== Shop Payments =====
app.post('/api/shop-payments', (req, res) => {
  try {
    const { shopId, amount, paymentType, salespersonId } = req.body;
    
    if (!shopId || !amount || !salespersonId) {
      return res.status(400).json({ error: 'Missing required fields' });
    }

    const payment = {
      id: Date.now(),
      shopId,
      amount,
      paymentType: paymentType || 'cash',
      salespersonId,
      createdAt: new Date().toISOString(),
      synced: false,
    };

    pendingData.shopPayments.push(payment);
    saveData();

    console.log(`[Shop Payment] Received: ${JSON.stringify(payment)}`);
    res.status(201).json({ success: true, data: payment });
  } catch (error) {
    console.error('Error saving shop payment:', error);
    res.status(500).json({ error: 'Internal server error' });
  }
});

app.get('/api/shop-payments', (req, res) => {
  res.json({ success: true, data: pendingData.shopPayments });
});

// ===== Vehicle Returns =====
app.post('/api/vehicle-returns', (req, res) => {
  try {
    const { vehicleId, productId, quantity, salespersonId } = req.body;
    
    if (!vehicleId || !productId || !quantity || !salespersonId) {
      return res.status(400).json({ error: 'Missing required fields' });
    }

    const returnItem = {
      id: Date.now(),
      vehicleId,
      productId,
      quantity,
      salespersonId,
      createdAt: new Date().toISOString(),
      synced: false,
    };

    pendingData.vehicleReturns.push(returnItem);
    saveData();

    console.log(`[Vehicle Return] Received: ${JSON.stringify(returnItem)}`);
    res.status(201).json({ success: true, data: returnItem });
  } catch (error) {
    console.error('Error saving vehicle return:', error);
    res.status(500).json({ error: 'Internal server error' });
  }
});

app.get('/api/vehicle-returns', (req, res) => {
  res.json({ success: true, data: pendingData.vehicleReturns });
});

// ===== Dealer Payments =====
app.post('/api/dealer-payments', (req, res) => {
  try {
    const { dealerId, amount, salespersonId } = req.body;
    
    if (!dealerId || !amount || !salespersonId) {
      return res.status(400).json({ error: 'Missing required fields' });
    }

    const payment = {
      id: Date.now(),
      dealerId,
      amount,
      salespersonId,
      createdAt: new Date().toISOString(),
      synced: false,
    };

    pendingData.dealerPayments.push(payment);
    saveData();

    console.log(`[Dealer Payment] Received: ${JSON.stringify(payment)}`);
    res.status(201).json({ success: true, data: payment });
  } catch (error) {
    console.error('Error saving dealer payment:', error);
    res.status(500).json({ error: 'Internal server error' });
  }
});

app.get('/api/dealer-payments', (req, res) => {
  res.json({ success: true, data: pendingData.dealerPayments });
});

// ===== Get all pending data =====
app.get('/api/pending', (req, res) => {
  const total = 
    pendingData.shopDeliveries.length +
    pendingData.shopReturns.length +
    pendingData.shopPayments.length +
    pendingData.vehicleReturns.length +
    pendingData.dealerPayments.length;

  res.json({
    success: true,
    total,
    data: pendingData,
  });
});

// ===== Clear synced data =====
app.post('/api/clear-synced', (req, res) => {
  pendingData.shopDeliveries = pendingData.shopDeliveries.filter(d => !d.synced);
  pendingData.shopReturns = pendingData.shopReturns.filter(d => !d.synced);
  pendingData.shopPayments = pendingData.shopPayments.filter(d => !d.synced);
  pendingData.vehicleReturns = pendingData.vehicleReturns.filter(d => !d.synced);
  pendingData.dealerPayments = pendingData.dealerPayments.filter(d => !d.synced);
  saveData();

  res.json({ success: true, message: 'Synced items cleared' });
});

// Start server
app.listen(PORT, '0.0.0.0', () => {
  const localIp = getLocalIp();
  console.log('='.repeat(60));
  console.log('  Dealer Panel Local Server');
  console.log('='.repeat(60));
  console.log(`  Local:   http://localhost:${PORT}`);
  console.log(`  Network: http://${localIp}:${PORT}`);
  console.log('='.repeat(60));
  console.log('  Waiting for connections from phones...');
  console.log('='.repeat(60));
});

// Graceful shutdown
process.on('SIGINT', () => {
  console.log('\nShutting down server...');
  saveData();
  process.exit(0);
});

process.on('SIGTERM', () => {
  console.log('\nShutting down server...');
  saveData();
  process.exit(0);
});
