// Network detection service for offline/online status
type NetworkStatusListener = (status: NetworkStatus) => void;

export interface NetworkStatus {
  isOnline: boolean;
  isLocalNetwork: boolean;
  localIp: string | null;
  hasInternet: boolean;
}

class NetworkService {
  private listeners: NetworkStatusListener[] = [];
  private currentStatus: NetworkStatus = {
    isOnline: navigator.onLine,
    isLocalNetwork: false,
    localIp: null,
    hasInternet: false,
  };
  private checkInterval: number | null = null;
  private readonly INTERNET_CHECK_URLS = [
    'https://www.google.com/generate_204',
    'https://httpbin.org/status/200',
    'https://jsonplaceholder.typicode.com/posts/1',
  ];
  private readonly CHECK_INTERVAL_MS = 10000; // Check every 10 seconds

  constructor() {
    this.init();
  }

  private init() {
    // Listen to browser online/offline events
    window.addEventListener('online', () => this.checkNetworkStatus());
    window.addEventListener('offline', () => this.updateStatus({ ...this.currentStatus, isOnline: false, hasInternet: false }));

    // Initial check
    this.checkNetworkStatus();

    // Periodic checks
    this.checkInterval = window.setInterval(() => {
      this.checkNetworkStatus();
    }, this.CHECK_INTERVAL_MS);
  }

  // Check if we have internet access
  private async checkInternetAccess(): Promise<boolean> {
    for (const url of this.INTERNET_CHECK_URLS) {
      try {
        const controller = new AbortController();
        const timeoutId = setTimeout(() => controller.abort(), 3000);
        
        const response = await fetch(url, {
          method: 'HEAD',
          mode: 'no-cors',
          signal: controller.signal,
        });
        
        clearTimeout(timeoutId);
        return true;
      } catch {
        continue;
      }
    }
    return false;
  }

  // Get local IP address using WebRTC
  private async getLocalIp(): Promise<string | null> {
    return new Promise((resolve) => {
      try {
        const pc = new RTCPeerConnection({ iceServers: [] });
        pc.createDataChannel('');
        
        pc.createOffer().then((offer) => {
          pc.setLocalDescription(offer);
        });

        pc.onicecandidate = (event) => {
          if (event.candidate) {
            const candidate = event.candidate.candidate;
            const ipMatch = candidate.match(/(\d{1,3}\.){3}\d{1,3}/);
            if (ipMatch) {
              const ip = ipMatch[0];
              // Filter out public IPs
              if (this.isPrivateIp(ip)) {
                pc.close();
                resolve(ip);
                return;
              }
            }
          }
        };

        // Timeout fallback
        setTimeout(() => {
          pc.close();
          resolve(null);
        }, 2000);
      } catch {
        resolve(null);
      }
    });
  }

  private isPrivateIp(ip: string): boolean {
    const parts = ip.split('.');
    if (parts.length !== 4) return false;
    
    const first = parseInt(parts[0], 10);
    const second = parseInt(parts[1], 10);
    
    if (isNaN(first) || isNaN(second)) return false;
    
    // 10.0.0.0 - 10.255.255.255
    if (first === 10) return true;
    
    // 172.16.0.0 - 172.31.255.255
    if (first === 172 && second >= 16 && second <= 31) return true;
    
    // 192.168.0.0 - 192.168.255.255
    if (first === 192 && second === 168) return true;
    
    return false;
  }

  // Check if connected to local network (even without internet)
  private checkLocalNetwork(): boolean {
    return this.currentStatus.localIp !== null;
  }

  // Main network status check
  async checkNetworkStatus(): Promise<NetworkStatus> {
    const isOnline = navigator.onLine;
    const localIp = await this.getLocalIp();
    const hasInternet = isOnline ? await this.checkInternetAccess() : false;
    const isLocalNetwork = localIp !== null;

    const newStatus: NetworkStatus = {
      isOnline,
      isLocalNetwork,
      localIp,
      hasInternet,
    };

    // Only update if something changed
    if (JSON.stringify(newStatus) !== JSON.stringify(this.currentStatus)) {
      this.updateStatus(newStatus);
    }

    return this.currentStatus;
  }

  private updateStatus(status: NetworkStatus) {
    this.currentStatus = status;
    this.notifyListeners();
  }

  private notifyListeners() {
    this.listeners.forEach((listener) => listener(this.currentStatus));
  }

  // Subscribe to network status changes
  subscribe(listener: NetworkStatusListener): () => void {
    this.listeners.push(listener);
    // Immediately notify with current status
    listener(this.currentStatus);
    
    // Return unsubscribe function
    return () => {
      this.listeners = this.listeners.filter((l) => l !== listener);
    };
  }

  // Get current status
  getStatus(): NetworkStatus {
    return this.currentStatus;
  }

  // Check if we can sync with server
  canSync(): boolean {
    return this.currentStatus.hasInternet;
  }

  // Check if we can receive data from local network
  canReceiveLocalData(): boolean {
    return this.currentStatus.isLocalNetwork;
  }

  // Cleanup
  destroy() {
    if (this.checkInterval) {
      clearInterval(this.checkInterval);
    }
    this.listeners = [];
  }
}

// Singleton instance
export const networkService = new NetworkService();
export default networkService;
