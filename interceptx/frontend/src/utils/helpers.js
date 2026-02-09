/**
 * Safe utility functions to prevent common crashes
 */

/**
 * Safely parse JSON with fallback
 * @param {string} jsonString 
 * @param {any} fallback 
 * @returns {any}
 */
export const safeJsonParse = (jsonString, fallback = null) => {
  try {
    return JSON.parse(jsonString);
  } catch (error) {
    console.error('JSON parse error:', error);
    return fallback;
  }
};

/**
 * Safely stringify JSON with fallback
 * @param {any} obj 
 * @param {string} fallback 
 * @returns {string}
 */
export const safeJsonStringify = (obj, fallback = '{}') => {
  try {
    return JSON.stringify(obj);
  } catch (error) {
    console.error('JSON stringify error:', error);
    return fallback;
  }
};

/**
 * Safe array access with default
 * @param {Array} arr 
 * @param {number} index 
 * @param {any} defaultValue 
 * @returns {any}
 */
export const safeArrayAccess = (arr, index, defaultValue = null) => {
  if (!Array.isArray(arr) || index < 0 || index >= arr.length) {
    return defaultValue;
  }
  return arr[index];
};

/**
 * Safe object property access
 * @param {Object} obj 
 * @param {string} path - dot notation path like 'user.profile.name'
 * @param {any} defaultValue 
 * @returns {any}
 */
export const safeGet = (obj, path, defaultValue = null) => {
  try {
    const keys = path.split('.');
    let result = obj;
    
    for (const key of keys) {
      if (result === null || result === undefined) {
        return defaultValue;
      }
      result = result[key];
    }
    
    return result !== undefined ? result : defaultValue;
  } catch (error) {
    console.error('Safe get error:', error);
    return defaultValue;
  }
};

/**
 * Safe number parsing
 * @param {any} value 
 * @param {number} defaultValue 
 * @returns {number}
 */
export const safeParseInt = (value, defaultValue = 0) => {
  const parsed = parseInt(value, 10);
  return isNaN(parsed) ? defaultValue : parsed;
};

export const safeParseFloat = (value, defaultValue = 0) => {
  const parsed = parseFloat(value);
  return isNaN(parsed) ? defaultValue : parsed;
};

/**
 * Safe function call with error handling
 * @param {Function} fn 
 * @param {any} fallback 
 * @param  {...any} args 
 * @returns {any}
 */
export const safeFunctionCall = (fn, fallback = null, ...args) => {
  try {
    if (typeof fn === 'function') {
      return fn(...args);
    }
    return fallback;
  } catch (error) {
    console.error('Function call error:', error);
    return fallback;
  }
};

/**
 * Debounce function to prevent excessive calls
 * @param {Function} func 
 * @param {number} wait 
 * @returns {Function}
 */
export const debounce = (func, wait = 300) => {
  let timeout;
  return function executedFunction(...args) {
    const later = () => {
      clearTimeout(timeout);
      func(...args);
    };
    clearTimeout(timeout);
    timeout = setTimeout(later, wait);
  };
};

/**
 * Retry async function with exponential backoff
 * @param {Function} fn 
 * @param {number} maxRetries 
 * @param {number} delay 
 * @returns {Promise}
 */
export const retryAsync = async (fn, maxRetries = 3, delay = 1000) => {
  for (let i = 0; i < maxRetries; i++) {
    try {
      return await fn();
    } catch (error) {
      if (i === maxRetries - 1) throw error;
      await new Promise(resolve => setTimeout(resolve, delay * Math.pow(2, i)));
    }
  }
};

export default {
  safeJsonParse,
  safeJsonStringify,
  safeArrayAccess,
  safeGet,
  safeParseInt,
  safeParseFloat,
  safeFunctionCall,
  debounce,
  retryAsync
};
