<template>
  <div id="app">
    <div class="container">
      <!-- Background video for login page -->
      <video 
        v-if="!token" 
        class="background-video" 
        autoplay 
        muted 
        loop 
        playsinline
      >
        <source src="/hand_gun_-_Made_with_Clipchamp.mp4" type="video/mp4">
        Your browser does not support the video tag.
      </video>
      
      <!-- Dark overlay for better text readability -->
      <div v-if="!token" class="video-overlay"></div>

      <!-- Show title only if the user is not logged in (no token) -->
      <h1 v-if="!token" class="title">Weapon Detection System</h1>

      <!-- Login/Register Form -->
      <div v-if="!token" class="auth-form">
        <div class="form-toggle">
          <button 
            @click="isRegisterMode = false" 
            :class="{ active: !isRegisterMode }"
            class="toggle-btn"
          >
            Login
          </button>
          <button 
            @click="isRegisterMode = true" 
            :class="{ active: isRegisterMode }"
            class="toggle-btn"
          >
            Register
          </button>
        </div>

        <div class="input-container">
          <input
            v-model="username"
            placeholder="Username (min 3 characters)"
            class="input-field"
            :class="{ error: usernameError }"
            @input="clearErrors"
          />
          <input
            type="password"
            v-model="password"
            :placeholder="isRegisterMode ? 'Password (min 6 characters)' : 'Password'"
            class="input-field"
            :class="{ error: passwordError }"
            @input="clearErrors"
          />
          
          <div v-if="errorMessage" class="error-message">{{ errorMessage }}</div>
          <div v-if="successMessage" class="success-message">{{ successMessage }}</div>
          
          <button 
            @click="isRegisterMode ? register() : login()" 
            class="auth-btn"
            :disabled="isLoading"
          >
            {{ isLoading ? 'Please wait...' : (isRegisterMode ? 'Create Account' : 'Login') }}
          </button>
        </div>
      </div>

      <!-- Main App Container -->
      <div v-else class="main-app">
        <!-- Navigation Header -->
        <div class="nav-header">
          <div class="nav-left">
            <h2 class="app-title">Weapon Detection System</h2>
            <div class="nav-tabs">
              <button 
                @click="activeTab = 'stream'" 
                :class="{ active: activeTab === 'stream' }"
                class="nav-tab"
              >
                Live Stream
              </button>
              <button 
                @click="activeTab = 'dashboard'" 
                :class="{ active: activeTab === 'dashboard' }"
                class="nav-tab"
              >
                Dashboard
              </button>
              <button 
                @click="activeTab = 'settings'" 
                :class="{ active: activeTab === 'settings' }"
                class="nav-tab"
              >
                Settings
              </button>
            </div>
          </div>
          <div class="user-info">
            <span class="username-display">{{ currentUsername }}</span>
            <button @click="logout" class="logout-btn">Logout</button>
          </div>
        </div>

        <!-- Content Area -->
        <div class="content-area">
          <!-- Live Stream Tab -->
          <div v-if="activeTab === 'stream'" class="stream-tab">
            <div class="stream-controls">
              <h3>Weapon Detection Preferences</h3>
              <div class="weapon-filters">
                <label v-for="pref in weaponPreferences" :key="pref.weapon_type" class="weapon-checkbox">
                  <input 
                    type="checkbox" 
                    :checked="pref.is_enabled"
                    @change="updateWeaponPreference(pref.weapon_type, $event.target.checked)"
                  />
                  <span class="weapon-name">{{ formatWeaponName(pref.weapon_type) }}</span>
                </label>
              </div>
              <button @click="savePreferences" class="save-preferences-btn" :disabled="isSavingPrefs">
                {{ isSavingPrefs ? 'Saving...' : 'Save Preferences' }}
              </button>
            </div>
            
            <div class="stream-container">
              <h3 class="stream-title">Live Detection Feed</h3>
              <img :src="videoUrl" class="video-stream" alt="AI Stream" />
              
              <!-- Recent Detections -->
              <div class="recent-detections">
                <h4>Recent Detections</h4>
                <div v-if="recentDetections.length === 0" class="no-detections">
                  No detections yet today
                </div>
                <div v-else class="detection-list">
                  <div v-for="(detection, index) in recentDetections.slice(0, 5)" :key="index" class="detection-item">
                    <span class="weapon-type">{{ formatWeaponName(detection.weapon_type) }}</span>
                    <span class="confidence">{{ Math.round(detection.confidence_score * 100) }}%</span>
                    <span class="time">{{ formatTime(detection.detection_time) }}</span>
                  </div>
                </div>
              </div>
            </div>
          </div>

          <!-- Dashboard Tab -->
          <div v-if="activeTab === 'dashboard'" class="dashboard-tab">
            <div class="dashboard-header">
              <h3>Detection Analytics</h3>
              <div class="date-filter">
                <label>View last:</label>
                <select v-model="dashboardDays" @change="loadDashboardData" class="date-select">
                  <option value="1">1 day</option>
                  <option value="7">7 days</option>
                  <option value="30">30 days</option>
                  <option value="90">90 days</option>
                </select>
              </div>
            </div>

            <div class="dashboard-content">
              <!-- Summary Cards -->
              <div class="summary-cards">
                <div class="summary-card">
                  <h4>Total Detections</h4>
                  <div class="card-value">{{ totalDetections }}</div>
                </div>
                <div class="summary-card">
                  <h4>Most Detected</h4>
                  <div class="card-value">{{ mostDetectedWeapon }}</div>
                </div>
                <div class="summary-card">
                  <h4>Avg Confidence</h4>
                  <div class="card-value">{{ avgConfidence }}%</div>
                </div>
              </div>

              <!-- Charts Section -->
              <div class="charts-section">
                <!-- Weapon Distribution Chart -->
                <div class="chart-container">
                  <h4>Detection by Weapon Type</h4>
                  <div class="weapon-chart">
                    <div v-for="weapon in weaponTotals" :key="weapon.weapon_type" class="weapon-bar">
                      <div class="weapon-label">{{ formatWeaponName(weapon.weapon_type) }}</div>
                      <div class="bar-container">
                        <div 
                          class="bar" 
                          :style="{ width: (weapon.total / maxDetections) * 100 + '%' }"
                        ></div>
                        <span class="bar-value">{{ weapon.total }}</span>
                      </div>
                    </div>
                  </div>
                </div>

                <!-- Daily Timeline -->
                <div class="chart-container">
                  <h4>Daily Detection Timeline</h4>
                  <div class="timeline-chart">
                    <div v-for="day in dailyTimeline" :key="day.date" class="timeline-day">
                      <div class="day-label">{{ formatDate(day.date) }}</div>
                      <div class="day-detections">
                        <div v-for="(weapon, weaponIndex) in day.weapons" :key="weaponIndex" class="weapon-dot"
                             :class="weapon.type" :title="`${weapon.type}: ${weapon.count}`"
                             :style="{ opacity: Math.max(0.3, weapon.count / 10) }">
                        </div>
                        <span class="day-total">{{ day.total }}</span>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>

          <!-- Settings Tab -->
          <div v-if="activeTab === 'settings'" class="settings-tab">
            <div class="settings-section">
              <h3>Account Settings</h3>
              <div class="setting-item">
                <label>Username:</label>
                <span class="setting-value">{{ currentUsername }}</span>
              </div>
              <div class="setting-item">
                <label>Member since:</label>
                <span class="setting-value">{{ formatDate(userCreatedAt) }}</span>
              </div>
            </div>

            <div class="settings-section">
              <h3>Security</h3>
              <button @click="showChangePassword = true" class="settings-btn">Change Password</button>
            </div>

            <div class="settings-section">
              <h3>Data Management</h3>
              <button @click="exportData" class="settings-btn" :disabled="isExporting">
                {{ isExporting ? 'Exporting...' : 'Export Detection Data' }}
              </button>
            </div>

            <div class="settings-section danger-zone">
              <h3>Danger Zone</h3>
              <button @click="showDeleteConfirm = true" class="settings-btn danger">Delete Account</button>
            </div>
          </div>
        </div>
      </div>

      <!-- Change Password Modal -->
      <div v-if="showChangePassword" class="modal-overlay" @click="closeChangePasswordModal">
        <div class="modal" @click.stop>
          <h3>Change Password</h3>
          <div class="password-form">
            <input
              type="password"
              v-model="currentPasswordInput"
              placeholder="Current Password"
              class="input-field"
              :class="{ error: changePasswordError }"
              @input="clearChangePasswordErrors"
            />
            <input
              type="password"
              v-model="newPasswordInput"
              placeholder="New Password (min 6 characters)"
              class="input-field"
              :class="{ error: changePasswordError }"
              @input="clearChangePasswordErrors"
            />
            <input
              type="password"
              v-model="confirmPasswordInput"
              placeholder="Confirm New Password"
              class="input-field"
              :class="{ error: changePasswordError }"
              @input="clearChangePasswordErrors"
            />
            
            <div v-if="changePasswordError" class="error-message">{{ changePasswordErrorMessage }}</div>
            <div v-if="changePasswordSuccess" class="success-message">{{ changePasswordSuccessMessage }}</div>
          </div>
          
          <div class="modal-actions">
            <button @click="closeChangePasswordModal" class="cancel-btn">Cancel</button>
            <button @click="changePassword" class="confirm-btn" :disabled="isLoading">
              {{ isLoading ? 'Changing...' : 'Change Password' }}
            </button>
          </div>
        </div>
      </div>

      <!-- Delete Account Confirmation Modal -->
      <div v-if="showDeleteConfirm" class="modal-overlay" @click="showDeleteConfirm = false">
        <div class="modal" @click.stop>
          <h3>Delete Account</h3>
          <p>Are you sure you want to delete your account? This will permanently delete all your detection data and cannot be undone.</p>
          <div class="modal-actions">
            <button @click="showDeleteConfirm = false" class="cancel-btn">Cancel</button>
            <button @click="deleteAccount" class="delete-confirm-btn" :disabled="isLoading">
              {{ isLoading ? 'Deleting...' : 'Yes, Delete My Account' }}
            </button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, computed } from "vue"

// Auth state
const username = ref("admin")
const password = ref("admin123")
const token = ref("")
const isRegisterMode = ref(false)
const errorMessage = ref("")
const successMessage = ref("")
const usernameError = ref(false)
const passwordError = ref(false)
const isLoading = ref(false)
const currentUsername = ref("")
const userCreatedAt = ref("")

// App state
const activeTab = ref("stream")
const videoUrl = ref("")

// Weapon preferences
const weaponPreferences = ref([])
const isSavingPrefs = ref(false)

// Dashboard state
const dashboardData = ref(null)
const dashboardDays = ref(7)
const recentDetections = ref([])

// Modal states
const showChangePassword = ref(false)
const showDeleteConfirm = ref(false)
const currentPasswordInput = ref("")
const newPasswordInput = ref("")
const confirmPasswordInput = ref("")
const changePasswordError = ref(false)
const changePasswordErrorMessage = ref("")
const changePasswordSuccess = ref(false)
const changePasswordSuccessMessage = ref("")
const isExporting = ref(false)

// Computed properties for dashboard
const totalDetections = computed(() => {
  if (!dashboardData.value) return 0
  return dashboardData.value.weapon_totals.reduce((sum, weapon) => sum + weapon.total, 0)
})

const mostDetectedWeapon = computed(() => {
  if (!dashboardData.value || dashboardData.value.weapon_totals.length === 0) return "None"
  const top = dashboardData.value.weapon_totals[0]
  return formatWeaponName(top.weapon_type)
})

const avgConfidence = computed(() => {
  if (!dashboardData.value || dashboardData.value.weapon_totals.length === 0) return 0
  const avgConf = dashboardData.value.weapon_totals.reduce((sum, weapon) => 
    sum + (weapon.avg_conf || 0), 0) / dashboardData.value.weapon_totals.length
  return Math.round(avgConf * 100)
})

const weaponTotals = computed(() => {
  return dashboardData.value ? dashboardData.value.weapon_totals : []
})

const maxDetections = computed(() => {
  if (!weaponTotals.value.length) return 1
  return Math.max(...weaponTotals.value.map(w => w.total))
})

const dailyTimeline = computed(() => {
  if (!dashboardData.value) return []
  
  const timeline = {}
  dashboardData.value.daily_summary.forEach(item => {
    if (!timeline[item.detection_date]) {
      timeline[item.detection_date] = {
        date: item.detection_date,
        weapons: [],
        total: 0
      }
    }
    timeline[item.detection_date].weapons.push({
      type: item.weapon_type,
      count: item.total_detections
    })
    timeline[item.detection_date].total += item.total_detections
  })
  
  return Object.values(timeline).sort((a, b) => new Date(b.date) - new Date(a.date))
})

onMounted(async () => {
  // Force remove scrollbars
  document.documentElement.style.overflow = 'hidden'
  document.body.style.overflow = 'hidden'
  document.documentElement.style.height = '100%'
  document.body.style.height = '100%'
  document.documentElement.style.margin = '0'
  document.body.style.margin = '0'
  document.documentElement.style.padding = '0'
  document.body.style.padding = '0'

  // Check for existing token
  const savedToken = localStorage.getItem('authToken')
  const savedUsername = localStorage.getItem('currentUsername')
  if (savedToken && savedUsername) {
    token.value = savedToken
    currentUsername.value = savedUsername
    videoUrl.value = `/api/video?token=${token.value}`
    await Promise.all([
      fetchUserInfo(),
      loadWeaponPreferences(),
      loadDashboardData()
    ])
    startDataRefresh()
  }
})

function startDataRefresh() {
  // Refresh dashboard data every 30 seconds
  setInterval(() => {
    if (activeTab.value === 'dashboard') {
      loadDashboardData()
    }
  }, 30000)
  
  // Refresh recent detections every 10 seconds
  setInterval(() => {
    if (activeTab.value === 'stream') {
      loadRecentDetections()
    }
  }, 10000)
}

// Auth functions
function clearErrors() {
  errorMessage.value = ""
  successMessage.value = ""
  usernameError.value = false
  passwordError.value = false
}

function validateInput() {
  let isValid = true
  
  if (username.value.trim().length < 3) {
    usernameError.value = true
    errorMessage.value = "Username must be at least 3 characters long"
    isValid = false
  }
  
  if (isRegisterMode.value && password.value.length < 6) {
    passwordError.value = true
    errorMessage.value = "Password must be at least 6 characters long"
    isValid = false
  }
  
  return isValid
}

async function login() {
  if (!validateInput()) return
  
  isLoading.value = true
  clearErrors()
  
  try {
    const res = await fetch("/api/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ 
        username: username.value.trim(), 
        password: password.value 
      })
    })
    
    const data = await res.json()
    
    if (data.access_token) {
      token.value = data.access_token
      currentUsername.value = data.username
      videoUrl.value = `/api/video?token=${token.value}`
      
      localStorage.setItem('authToken', token.value)
      localStorage.setItem('currentUsername', currentUsername.value)
      
      await Promise.all([
        fetchUserInfo(),
        loadWeaponPreferences(),
        loadDashboardData()
      ])
      startDataRefresh()
    } else {
      errorMessage.value = data.error || "Login failed"
    }
  } catch (error) {
    errorMessage.value = "Network error. Please try again."
  }
  
  isLoading.value = false
}

async function register() {
  if (!validateInput()) return
  
  isLoading.value = true
  clearErrors()
  
  try {
    const res = await fetch("/api/register", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ 
        username: username.value.trim(), 
        password: password.value 
      })
    })
    
    const data = await res.json()
    
    if (res.status === 201) {
      successMessage.value = "Account created successfully! Please log in."
      isRegisterMode.value = false
      password.value = ""
    } else {
      errorMessage.value = data.error || "Registration failed"
    }
  } catch (error) {
    errorMessage.value = "Network error. Please try again."
  }
  
  isLoading.value = false
}

async function logout() {
  isLoading.value = true
  
  try {
    await fetch("/api/logout", {
      method: "POST",
      headers: { "Authorization": `Bearer ${token.value}` }
    })
  } catch (error) {
    console.log("Logout request failed, but continuing...")
  }
  
  // Clear state
  token.value = ""
  currentUsername.value = ""
  videoUrl.value = ""
  userCreatedAt.value = ""
  username.value = ""
  password.value = ""
  activeTab.value = "stream"
  dashboardData.value = null
  weaponPreferences.value = []
  
  localStorage.removeItem('authToken')
  localStorage.removeItem('currentUsername')
  
  isLoading.value = false
}

async function fetchUserInfo() {
  try {
    const res = await fetch("/api/user-info", {
      headers: { "Authorization": `Bearer ${token.value}` }
    })
    
    if (res.ok) {
      const data = await res.json()
      userCreatedAt.value = data.created_at
    }
  } catch (error) {
    console.log("Could not fetch user info")
  }
}

// Weapon preferences functions
async function loadWeaponPreferences() {
  try {
    const res = await fetch("/api/weapon-preferences", {
      headers: { "Authorization": `Bearer ${token.value}` }
    })
    
    if (res.ok) {
      const data = await res.json()
      weaponPreferences.value = data.preferences
    }
  } catch (error) {
    console.log("Could not load weapon preferences")
  }
}

function updateWeaponPreference(weaponType, enabled) {
  const pref = weaponPreferences.value.find(p => p.weapon_type === weaponType)
  if (pref) {
    pref.is_enabled = enabled
  }
}

async function savePreferences() {
  isSavingPrefs.value = true
  
  try {
    const res = await fetch("/api/weapon-preferences", {
      method: "POST",
      headers: { 
        "Content-Type": "application/json",
        "Authorization": `Bearer ${token.value}` 
      },
      body: JSON.stringify({ preferences: weaponPreferences.value })
    })
    
    if (res.ok) {
      // Show brief success indication
      setTimeout(() => {}, 1000)
    }
  } catch (error) {
    console.log("Could not save preferences")
  }
  
  isSavingPrefs.value = false
}

// Dashboard functions
async function loadDashboardData() {
  try {
    const res = await fetch(`/api/dashboard-data?days=${dashboardDays.value}`, {
      headers: { "Authorization": `Bearer ${token.value}` }
    })
    
    if (res.ok) {
      const data = await res.json()
      dashboardData.value = data
      recentDetections.value = data.recent_detections
    }
  } catch (error) {
    console.log("Could not load dashboard data")
  }
}

async function loadRecentDetections() {
  try {
    const res = await fetch(`/api/dashboard-data?days=1`, {
      headers: { "Authorization": `Bearer ${token.value}` }
    })
    
    if (res.ok) {
      const data = await res.json()
      recentDetections.value = data.recent_detections
    }
  } catch (error) {
    console.log("Could not load recent detections")
  }
}

async function exportData() {
  isExporting.value = true
  
  try {
    const res = await fetch(`/api/dashboard-data?days=365`, {
      headers: { "Authorization": `Bearer ${token.value}` }
    })
    
    if (res.ok) {
      const data = await res.json()
      
      // Create CSV content
      let csvContent = "Date,Weapon Type,Total Detections,Average Confidence\n"
      data.daily_summary.forEach(item => {
        csvContent += `${item.detection_date},${item.weapon_type},${item.total_detections},${item.avg_confidence}\n`
      })
      
      // Download CSV
      const blob = new Blob([csvContent], { type: 'text/csv' })
      const url = window.URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `weapon-detection-data-${new Date().toISOString().split('T')[0]}.csv`
      a.click()
      window.URL.revokeObjectURL(url)
    }
  } catch (error) {
    console.log("Could not export data")
  }
  
  isExporting.value = false
}

// Password change functions
function clearChangePasswordErrors() {
  changePasswordError.value = false
  changePasswordErrorMessage.value = ""
  changePasswordSuccess.value = false
  changePasswordSuccessMessage.value = ""
}

function closeChangePasswordModal() {
  showChangePassword.value = false
  currentPasswordInput.value = ""
  newPasswordInput.value = ""
  confirmPasswordInput.value = ""
  clearChangePasswordErrors()
}

function validatePasswordChange() {
  if (!currentPasswordInput.value) {
    changePasswordError.value = true
    changePasswordErrorMessage.value = "Please enter your current password"
    return false
  }
  
  if (newPasswordInput.value.length < 6) {
    changePasswordError.value = true
    changePasswordErrorMessage.value = "New password must be at least 6 characters long"
    return false
  }
  
  if (newPasswordInput.value !== confirmPasswordInput.value) {
    changePasswordError.value = true
    changePasswordErrorMessage.value = "New passwords do not match"
    return false
  }
  
  if (currentPasswordInput.value === newPasswordInput.value) {
    changePasswordError.value = true
    changePasswordErrorMessage.value = "New password must be different from current password"
    return false
  }
  
  return true
}

async function changePassword() {
  if (!validatePasswordChange()) return
  
  isLoading.value = true
  clearChangePasswordErrors()
  
  try {
    const res = await fetch("/api/change-password", {
      method: "POST",
      headers: { 
        "Content-Type": "application/json",
        "Authorization": `Bearer ${token.value}`
      },
      body: JSON.stringify({ 
        current_password: currentPasswordInput.value,
        new_password: newPasswordInput.value
      })
    })
    
    const data = await res.json()
    
    if (res.ok) {
      changePasswordSuccess.value = true
      changePasswordSuccessMessage.value = "Password changed successfully!"
      
      currentPasswordInput.value = ""
      newPasswordInput.value = ""
      confirmPasswordInput.value = ""
      
      setTimeout(() => {
        closeChangePasswordModal()
      }, 2000)
    } else {
      changePasswordError.value = true
      changePasswordErrorMessage.value = data.error || "Failed to change password"
    }
  } catch (error) {
    changePasswordError.value = true
    changePasswordErrorMessage.value = "Network error. Please try again."
  }
  
  isLoading.value = false
}

async function deleteAccount() {
  isLoading.value = true
  
  try {
    const res = await fetch("/api/delete-account", {
      method: "DELETE",
      headers: { "Authorization": `Bearer ${token.value}` }
    })
    
    if (res.ok) {
      showDeleteConfirm.value = false
      successMessage.value = "Account deleted successfully"
      await logout()
    } else {
      const data = await res.json()
      errorMessage.value = data.error || "Failed to delete account"
    }
  } catch (error) {
    errorMessage.value = "Network error. Please try again."
  }
  
  isLoading.value = false
  showDeleteConfirm.value = false
}

// Utility functions
function formatWeaponName(weaponType) {
  const names = {
    'knife': 'Knife',
    'pistol': 'Pistol', 
    'heavy_weapon': 'Heavy Weapon'
  }
  return names[weaponType] || weaponType.charAt(0).toUpperCase() + weaponType.slice(1)
}

function formatDate(dateString) {
  try {
    return new Date(dateString).toLocaleDateString()
  } catch {
    return dateString
  }
}

function formatTime(timeString) {
  try {
    return new Date(timeString).toLocaleTimeString()
  } catch {
    return timeString
  }
}
</script>

<style>
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
}
</style>

<style scoped>
#app {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  overflow: hidden;
}

.container {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background-color: #f8f9fa;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
  overflow: hidden;
}

/* Login page styles */
.background-video {
  position: fixed;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  object-fit: cover;
  z-index: -2;
}

.video-overlay {
  position: fixed;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  background: rgba(0, 0, 0, 0.4);
  z-index: -1;
}

.title {
  font-size: 2.5rem;
  color: #ffffff;
  margin: 20px 0;
  font-weight: 300;
  text-shadow: 2px 2px 4px rgba(0, 0, 0, 0.8);
  z-index: 1;
}

.auth-form {
  background: rgba(255, 255, 255, 0.95);
  backdrop-filter: blur(10px);
  padding: 30px;
  border-radius: 12px;
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.3);
  width: 400px;
  max-width: 90vw;
  z-index: 1;
}

.form-toggle {
  display: flex;
  margin-bottom: 25px;
  border-radius: 8px;
  overflow: hidden;
  border: 1px solid #e0e0e0;
}

.toggle-btn {
  flex: 1;
  padding: 12px;
  background: #f8f9fa;
  border: none;
  cursor: pointer;
  font-size: 1rem;
  transition: all 0.3s ease;
}

.toggle-btn.active {
  background: #4a90e2;
  color: white;
}

.input-container {
  display: flex;
  flex-direction: column;
  gap: 15px;
}

.input-field {
  padding: 14px;
  border: 2px solid #e0e0e0;
  border-radius: 8px;
  font-size: 1rem;
  transition: border-color 0.3s ease;
  background: rgba(255, 255, 255, 0.9);
}

.input-field:focus {
  border-color: #4a90e2;
  outline: none;
}

.input-field.error {
  border-color: #e74c3c;
}

.error-message {
  color: #e74c3c;
  font-size: 0.9rem;
  text-align: left;
}

.success-message {
  color: #27ae60;
  font-size: 0.9rem;
  text-align: left;
}

.auth-btn {
  padding: 14px 20px;
  background-color: #4a90e2;
  color: white;
  border: none;
  border-radius: 8px;
  cursor: pointer;
  font-size: 1rem;
  transition: background-color 0.3s ease;
}

.auth-btn:hover:not(:disabled) {
  background-color: #357ab7;
}

.auth-btn:disabled {
  background-color: #bdc3c7;
  cursor: not-allowed;
}

/* Main app styles */
.main-app {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  display: flex;
  flex-direction: column;
  background-color: #f8f9fa;
}

.nav-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 15px 25px;
  background: white;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
  z-index: 10;
}

.nav-left {
  display: flex;
  align-items: center;
  gap: 30px;
}

.app-title {
  font-size: 1.5rem;
  color: #2c3e50;
  font-weight: 600;
}

.nav-tabs {
  display: flex;
  gap: 5px;
}

.nav-tab {
  padding: 10px 20px;
  background: transparent;
  border: none;
  border-radius: 6px;
  cursor: pointer;
  font-size: 1rem;
  color: #7f8c8d;
  transition: all 0.3s ease;
}

.nav-tab.active {
  background: #4a90e2;
  color: white;
}

.nav-tab:hover:not(.active) {
  background: #ecf0f1;
}

.user-info {
  display: flex;
  align-items: center;
  gap: 15px;
}

.username-display {
  font-weight: 600;
  color: #2c3e50;
}

.logout-btn {
  padding: 8px 16px;
  background-color: #95a5a6;
  color: white;
  border: none;
  border-radius: 6px;
  cursor: pointer;
  transition: background-color 0.3s ease;
}

.logout-btn:hover {
  background-color: #7f8c8d;
}

.content-area {
  flex: 1;
  overflow-y: auto;
  padding: 25px;
}

/* Stream tab styles */
.stream-tab {
  display: flex;
  flex-direction: column;
  gap: 25px;
}

.stream-controls {
  background: white;
  padding: 20px;
  border-radius: 12px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.stream-controls h3 {
  margin-bottom: 15px;
  color: #2c3e50;
}

.weapon-filters {
  display: flex;
  flex-wrap: wrap;
  gap: 15px;
  margin-bottom: 20px;
}

.weapon-checkbox {
  display: flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
  padding: 8px 12px;
  border-radius: 6px;
  transition: background-color 0.3s ease;
}

.weapon-checkbox:hover {
  background-color: #f8f9fa;
}

.weapon-checkbox input {
  margin: 0;
}

.weapon-name {
  font-weight: 500;
  color: #2c3e50;
}

.save-preferences-btn {
  padding: 10px 20px;
  background-color: #27ae60;
  color: white;
  border: none;
  border-radius: 6px;
  cursor: pointer;
  transition: background-color 0.3s ease;
}

.save-preferences-btn:hover:not(:disabled) {
  background-color: #219a52;
}

.save-preferences-btn:disabled {
  background-color: #bdc3c7;
  cursor: not-allowed;
}

.stream-container {
  background: white;
  padding: 20px;
  border-radius: 12px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
  text-align: center;
}

.stream-title {
  font-size: 1.5rem;
  margin-bottom: 20px;
  color: #2c3e50;
}

.video-stream {
  max-width: 100%;
  max-height: 60vh;
  border-radius: 8px;
  border: 1px solid #ddd;
  margin-bottom: 20px;
}

.recent-detections {
  text-align: left;
}

.recent-detections h4 {
  color: #2c3e50;
  margin-bottom: 10px;
}

.no-detections {
  color: #7f8c8d;
  font-style: italic;
}

.detection-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.detection-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 12px;
  background: #f8f9fa;
  border-radius: 6px;
}

.weapon-type {
  font-weight: 600;
  color: #e74c3c;
}

.confidence {
  color: #f39c12;
  font-weight: 500;
}

.time {
  color: #7f8c8d;
  font-size: 0.9rem;
}

/* Dashboard styles */
.dashboard-tab {
  display: flex;
  flex-direction: column;
  gap: 25px;
}

.dashboard-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  background: white;
  padding: 20px;
  border-radius: 12px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.dashboard-header h3 {
  color: #2c3e50;
}

.date-filter {
  display: flex;
  align-items: center;
  gap: 10px;
}

.date-select {
  padding: 8px 12px;
  border: 1px solid #ddd;
  border-radius: 6px;
  background: white;
}

.dashboard-content {
  display: flex;
  flex-direction: column;
  gap: 25px;
}

.summary-cards {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 20px;
}

.summary-card {
  background: white;
  padding: 25px;
  border-radius: 12px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
  text-align: center;
}

.summary-card h4 {
  color: #7f8c8d;
  font-size: 0.9rem;
  text-transform: uppercase;
  letter-spacing: 1px;
  margin-bottom: 10px;
}

.card-value {
  font-size: 2rem;
  font-weight: 700;
  color: #2c3e50;
}

.charts-section {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 25px;
}

.chart-container {
  background: white;
  padding: 25px;
  border-radius: 12px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.chart-container h4 {
  color: #2c3e50;
  margin-bottom: 20px;
}

.weapon-chart {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.weapon-bar {
  display: flex;
  align-items: center;
  gap: 15px;
}

.weapon-label {
  min-width: 100px;
  font-weight: 500;
  color: #2c3e50;
}

.bar-container {
  flex: 1;
  display: flex;
  align-items: center;
  gap: 10px;
}

.bar {
  height: 20px;
  background: linear-gradient(90deg, #4a90e2, #357ab7);
  border-radius: 10px;
  min-width: 4px;
}

.bar-value {
  font-weight: 600;
  color: #2c3e50;
}

.timeline-chart {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.timeline-day {
  display: flex;
  align-items: center;
  gap: 15px;
  padding: 10px 0;
  border-bottom: 1px solid #ecf0f1;
}

.day-label {
  min-width: 80px;
  font-weight: 500;
  color: #2c3e50;
}

.day-detections {
  display: flex;
  align-items: center;
  gap: 8px;
}

.weapon-dot {
  width: 12px;
  height: 12px;
  border-radius: 50%;
  background: #4a90e2;
}

.weapon-dot.knife { background: #e74c3c; }
.weapon-dot.pistol { background: #f39c12; }
.weapon-dot.heavy_weapon { background: #8e44ad; }

.day-total {
  font-weight: 600;
  color: #2c3e50;
  margin-left: auto;
}

/* Settings styles */
.settings-tab {
  display: flex;
  flex-direction: column;
  gap: 25px;
}

.settings-section {
  background: white;
  padding: 25px;
  border-radius: 12px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.settings-section h3 {
  color: #2c3e50;
  margin-bottom: 15px;
}

.setting-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 10px 0;
  border-bottom: 1px solid #ecf0f1;
}

.setting-item:last-child {
  border-bottom: none;
}

.setting-item label {
  font-weight: 500;
  color: #2c3e50;
}

.setting-value {
  color: #7f8c8d;
}

.settings-btn {
  padding: 10px 20px;
  background-color: #4a90e2;
  color: white;
  border: none;
  border-radius: 6px;
  cursor: pointer;
  font-size: 1rem;
  transition: background-color 0.3s ease;
}

.settings-btn:hover:not(:disabled) {
  background-color: #357ab7;
}

.settings-btn:disabled {
  background-color: #bdc3c7;
  cursor: not-allowed;
}

.settings-btn.danger {
  background-color: #e74c3c;
}

.settings-btn.danger:hover:not(:disabled) {
  background-color: #c0392b;
}

.danger-zone {
  border: 2px solid #e74c3c;
  border-radius: 12px !important;
}

.danger-zone h3 {
  color: #e74c3c;
}

/* Modal styles */
.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
}

.modal {
  background: white;
  padding: 30px;
  border-radius: 12px;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.3);
  max-width: 400px;
  width: 90%;
  text-align: center;
}

.modal h3 {
  margin-bottom: 20px;
  font-size: 1.5rem;
  color: #2c3e50;
}

.modal p {
  color: #2c3e50;
  margin-bottom: 25px;
  line-height: 1.5;
}

.password-form {
  display: flex;
  flex-direction: column;
  gap: 15px;
  margin-bottom: 25px;
}

.modal-actions {
  display: flex;
  gap: 15px;
  justify-content: center;
}

.cancel-btn {
  padding: 10px 20px;
  background-color: #95a5a6;
  color: white;
  border: none;
  border-radius: 6px;
  cursor: pointer;
  font-size: 1rem;
  transition: background-color 0.3s ease;
}

.cancel-btn:hover {
  background-color: #7f8c8d;
}

.confirm-btn {
  padding: 10px 20px;
  background-color: #4a90e2;
  color: white;
  border: none;
  border-radius: 6px;
  cursor: pointer;
  font-size: 1rem;
  transition: background-color 0.3s ease;
}

.confirm-btn:hover:not(:disabled) {
  background-color: #357ab7;
}

.confirm-btn:disabled {
  background-color: #bdc3c7;
  cursor: not-allowed;
}

.delete-confirm-btn {
  padding: 10px 20px;
  background-color: #e74c3c;
  color: white;
  border: none;
  border-radius: 6px;
  cursor: pointer;
  font-size: 1rem;
  transition: background-color 0.3s ease;
}

.delete-confirm-btn:hover:not(:disabled) {
  background-color: #c0392b;
}

.delete-confirm-btn:disabled {
  background-color: #bdc3c7;
  cursor: not-allowed;
}

/* Responsive design */
@media (max-width: 1024px) {
  .charts-section {
    grid-template-columns: 1fr;
  }
  
  .nav-left {
    flex-direction: column;
    align-items: flex-start;
    gap: 15px;
  }
  
  .nav-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 15px;
  }
  
  .dashboard-header {
    flex-direction: column;
    gap: 15px;
    align-items: flex-start;
  }
}

@media (max-width: 768px) {
  .content-area {
    padding: 15px;
  }
  
  .summary-cards {
    grid-template-columns: 1fr;
  }
  
  .weapon-filters {
    flex-direction: column;
  }
  
  .nav-tabs {
    flex-wrap: wrap;
  }
  
  .modal {
    max-width: 95%;
    padding: 20px;
  }
  
  .timeline-day {
    flex-direction: column;
    align-items: flex-start;
    gap: 8px;
  }
  
  .day-detections {
    align-self: stretch;
    justify-content: space-between;
  }
  
  .weapon-label {
    min-width: 80px;
  }
}
</style>