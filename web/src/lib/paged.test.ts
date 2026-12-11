import { ref } from 'vue'
import { describe, expect, it } from 'vitest'
import { usePaged } from './paged'

describe('usePaged', () => {
  it('fatia e volta à primeira página quando a lista encolhe', () => {
    const items = ref([1, 2, 3, 4, 5])
    const p = usePaged(items, 2)
    expect(p.visible.value).toEqual([1, 2])
    p.go(4)
    expect(p.visible.value).toEqual([5])
    items.value = [1]
    return Promise.resolve().then(() => expect(p.offset.value).toBe(0))
  })
})
