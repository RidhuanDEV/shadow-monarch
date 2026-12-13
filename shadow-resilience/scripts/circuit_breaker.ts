export type Failure = 'dependency' | 'caller' | 'business' | 'unknown'
export type CircuitState = 'CLOSED' | 'OPEN' | 'HALF_OPEN'

export class CircuitBreaker {
  private epoch = 0
  private failures = 0
  private reopenAt = 0
  private probe = false
  private readonly threshold: number
  private readonly cooldown: number
  private readonly classify: (error: unknown) => Failure
  private readonly now: () => number

  constructor(threshold: number, cooldown: number, classify: (error: unknown) => Failure,
              now: () => number = () => performance.now()) {
    if (!Number.isSafeInteger(threshold) || threshold < 1 || !Number.isFinite(cooldown) || cooldown <= 0)
      throw new RangeError('Invalid circuit policy')
    this.threshold = threshold
    this.cooldown = cooldown
    this.classify = classify
    this.now = now
  }

  getState(): CircuitState {
    if (this.failures < this.threshold) return 'CLOSED'
    return this.now() < this.reopenAt ? 'OPEN' : 'HALF_OPEN'
  }

  async execute<T>(work: () => Promise<T>): Promise<T> {
    const state = this.getState()
    if (state === 'OPEN' || this.probe) throw new Error('CIRCUIT_OPEN')
    const epoch = this.epoch
    const probing = state === 'HALF_OPEN'
    if (probing) this.probe = true
    try {
      const result = await work()
      if (epoch === this.epoch) {
        this.failures = 0
        if (probing) this.epoch++
      }
      return result
    } catch (error: unknown) {
      if (epoch === this.epoch && this.classify(error) === 'dependency'
          && ++this.failures >= this.threshold) {
        this.epoch++
        this.reopenAt = this.now() + this.cooldown
      }
      throw error
    } finally {
      if (probing) this.probe = false
    }
  }
}
