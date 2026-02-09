/**
 * Safe localStorage wrapper with fallback
 * Handles cases where localStorage is not available (incognito, disabled, etc.)
 */

const memoryStorage = {};

const isLocalStorageAvailable = () => {
  try {
    const test = '__localStorage_test__';
    localStorage.setItem(test, test);
    localStorage.removeItem(test);
    return true;
  } catch (e) {
    return false;
  }
};

const useLocalStorage = isLocalStorageAvailable();

export const storage = {
  getItem: (key) => {
    try {
      if (useLocalStorage) {
        return localStorage.getItem(key);
      }
      return memoryStorage[key] || null;
    } catch (error) {
      console.error('Storage getItem error:', error);
      return memoryStorage[key] || null;
    }
  },

  setItem: (key, value) => {
    try {
      if (useLocalStorage) {
        localStorage.setItem(key, value);
      }
      memoryStorage[key] = value;
    } catch (error) {
      console.error('Storage setItem error:', error);
      memoryStorage[key] = value;
    }
  },

  removeItem: (key) => {
    try {
      if (useLocalStorage) {
        localStorage.removeItem(key);
      }
      delete memoryStorage[key];
    } catch (error) {
      console.error('Storage removeItem error:', error);
      delete memoryStorage[key];
    }
  },

  clear: () => {
    try {
      if (useLocalStorage) {
        localStorage.clear();
      }
      Object.keys(memoryStorage).forEach(key => delete memoryStorage[key]);
    } catch (error) {
      console.error('Storage clear error:', error);
      Object.keys(memoryStorage).forEach(key => delete memoryStorage[key]);
    }
  }
};

export default storage;
